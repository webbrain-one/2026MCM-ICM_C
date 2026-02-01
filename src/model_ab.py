from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    from scipy.optimize import linprog
    HAS_SCIPY = True
except Exception:
    HAS_SCIPY = False

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / 'data' / 'cleaned' / 'cleaned_long_weekly.csv'
RESULTS_DIR = ROOT / 'results' / 'task1'
FIG_DIR = ROOT / 'figures' / 'task1'

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

RANK_SEASONS = set([1, 2]) | set(range(28, 35))
W_JUDGE = 0.3
TEMP_K = 5.0
TEMP_JUDGE = 1.2
L2 = 1e-3
SMOOTH_LAMBDA = 0.1
DELTA_SMOOTH = 0.12
LR = 0.05
MAX_ITERS = 200
GRID_ITERS = 30
LOO_ITERS = 4
LOO_SAMPLE_WEEKS = 15
LOO_REPEATS = 2
SEED = 42
np.random.seed(SEED)


def softmax(x):
    x = np.asarray(x, dtype=float)
    x = x - np.max(x)
    ex = np.exp(x)
    s = ex.sum()
    if s == 0:
        return np.ones_like(ex) / len(ex)
    return ex / s


def safe_to_csv(df, path):
    try:
        df.to_csv(path, index=False)
        return str(path)
    except PermissionError:
        alt = path.with_name(path.stem + '_new' + path.suffix)
        df.to_csv(alt, index=False)
        print(f'PermissionError: wrote to {alt} instead of {path}')
        return str(alt)


def project_to_simplex(v):
    v = np.asarray(v, dtype=float)
    if v.sum() == 1 and np.all(v >= 0):
        return v
    n = len(v)
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u)
    rho = np.nonzero(u * np.arange(1, n + 1) > (cssv - 1))[0]
    if len(rho) == 0:
        return np.ones(n) / n
    rho = rho[-1]
    theta = (cssv[rho] - 1) / (rho + 1)
    return np.maximum(v - theta, 0.0)


def project_to_box_simplex(lower, upper, p0, tol=1e-9, max_iter=200):
    lower = np.asarray(lower, dtype=float)
    upper = np.asarray(upper, dtype=float)
    p = np.clip(np.asarray(p0, dtype=float), lower, upper)
    if lower.sum() > 1 + tol or upper.sum() < 1 - tol:
        return None
    for _ in range(max_iter):
        s = p.sum()
        if abs(s - 1.0) <= tol:
            return p
        if s < 1.0:
            room = upper - p
            total = room.sum()
            if total <= tol:
                return None
            p += room * (1.0 - s) / total
        else:
            room = p - lower
            total = room.sum()
            if total <= tol:
                return None
            p -= room * (s - 1.0) / total
        p = np.clip(p, lower, upper)
    return p


def judge_signal_for_group(g, method):
    j = g['judge_total'].to_numpy(dtype=float)
    n = len(j)
    if n <= 1:
        return np.ones_like(j)
    if method == 'percent':
        scores = j.copy()
    else:
        ranks = pd.Series(j).rank(ascending=False, method='average').to_numpy()
        scores = -ranks
    mu = np.mean(scores)
    sigma = np.std(scores)
    if sigma <= 1e-9:
        scores = np.zeros_like(scores)
    else:
        scores = (scores - mu) / sigma
    return softmax(scores / TEMP_JUDGE)


def build_constraints(j, bottom_set, rest_set):
    c = W_JUDGE / (1.0 - W_JUDGE)
    constraints = []
    for i in bottom_set:
        for r in rest_set:
            b = c * (j[r] - j[i])
            constraints.append((i, r, b))
    return constraints


def check_constraints(p, constraints, tol=1e-8):
    for i, r, b in constraints:
        if p[i] - p[r] > b + tol:
            return False
    return True


def repair_feasible_point(n, constraints, max_iter=400):
    p = np.ones(n) / n
    for _ in range(max_iter):
        violated = False
        for i, r, b in constraints:
            v = p[i] - p[r] - b
            if v > 0:
                delta = 0.5 * v
                p[i] -= delta
                p[r] += delta
                violated = True
        p = project_to_simplex(p)
        if not violated:
            break
    if check_constraints(p, constraints):
        return p
    return None


def sample_feasible_points(n, constraints, n_samples=300, max_tries=2000):
    samples = []
    for _ in range(max_tries):
        p = np.random.dirichlet(np.ones(n))
        if check_constraints(p, constraints):
            samples.append(p)
            if len(samples) >= n_samples:
                return samples
    seed = repair_feasible_point(n, constraints)
    if seed is None:
        return samples
    samples.append(seed)
    tries = 0
    while len(samples) < n_samples and tries < max_tries:
        noise = np.random.normal(scale=0.05, size=n)
        p = project_to_simplex(seed + noise)
        if check_constraints(p, constraints):
            samples.append(p)
        tries += 1
    return samples


def interval_bounds_general(j, bottom_set, rest_set, n_samples=300):
    n = len(j)
    constraints = build_constraints(j, bottom_set, rest_set)

    if HAS_SCIPY:
        A_ub = np.zeros((len(constraints), n))
        b_ub = np.zeros(len(constraints))
        for idx, (i, r, b) in enumerate(constraints):
            A_ub[idx, i] = 1.0
            A_ub[idx, r] = -1.0
            b_ub[idx] = b
        A_eq = np.ones((1, n))
        b_eq = np.array([1.0])
        bounds = [(0.0, None)] * n
        feasible = True
        lower = np.zeros(n)
        upper = np.zeros(n)
        # get a feasible point
        res0 = linprog(c=np.zeros(n), A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                       bounds=bounds, method='highs')
        if not res0.success:
            return None
        point = res0.x.copy()
        for k in range(n):
            c_min = np.zeros(n)
            c_min[k] = 1.0
            res_min = linprog(c=c_min, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                              bounds=bounds, method='highs')
            if not res_min.success:
                feasible = False
                break
            lower[k] = res_min.x[k]
            c_max = np.zeros(n)
            c_max[k] = -1.0
            res_max = linprog(c=c_max, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                              bounds=bounds, method='highs')
            if not res_max.success:
                feasible = False
                break
            upper[k] = res_max.x[k]
        if not feasible:
            return None
        return {
            'lower': lower,
            'upper': upper,
            'point': point,
            'feasible': True,
            'n_samples': 1,
        }

    samples = sample_feasible_points(n, constraints, n_samples=n_samples)
    if len(samples) == 0:
        return None
    mat = np.vstack(samples)
    return {
        'lower': mat.min(axis=0),
        'upper': mat.max(axis=0),
        'point': mat.mean(axis=0),
        'feasible': True,
        'n_samples': len(samples),
    }


def interval_bounds_multi(j, elim_idx, n_samples=300):
    n = len(j)
    bottom_set = set(elim_idx)
    rest_set = set(range(n)) - bottom_set
    if len(rest_set) == 0:
        return None
    return interval_bounds_general(j, bottom_set, rest_set, n_samples=n_samples)


def interval_bounds_bottom2(j, elim_idx, n_samples=200):
    n = len(j)
    elim = int(elim_idx)
    others = [i for i in range(n) if i != elim]
    if len(others) == 0:
        return None
    best_lower = None
    best_upper = None
    points = []
    total_samples = 0
    for other in others:
        bottom_set = {elim, other}
        rest_set = set(range(n)) - bottom_set
        if len(rest_set) == 0:
            continue
        res = interval_bounds_general(j, bottom_set, rest_set, n_samples=n_samples)
        if res is None:
            continue
        total_samples += res.get('n_samples', 1)
        points.append(res['point'])
        if best_lower is None:
            best_lower = res['lower'].copy()
            best_upper = res['upper'].copy()
        else:
            best_lower = np.minimum(best_lower, res['lower'])
            best_upper = np.maximum(best_upper, res['upper'])
    if best_lower is None:
        return None
    point = np.mean(points, axis=0) if points else None
    return {
        'lower': best_lower,
        'upper': best_upper,
        'point': point,
        'feasible': True,
        'n_samples': total_samples,
    }


def weighted_quantile(values, quantiles, sample_weight):
    values = np.asarray(values)
    quantiles = np.asarray(quantiles)
    sample_weight = np.asarray(sample_weight)
    sorter = np.argsort(values)
    values = values[sorter]
    sample_weight = sample_weight[sorter]
    cumulative = np.cumsum(sample_weight)
    if cumulative[-1] == 0:
        return np.full_like(quantiles, np.nan, dtype=float)
    cumulative = cumulative / cumulative[-1]
    return np.interp(quantiles, cumulative, values)


def interval_bounds_bottom2_credible(j, elim_idx, weights, n_samples=120, q_low=0.05, q_high=0.95):
    n = len(j)
    elim = int(elim_idx)
    if weights is None:
        return None
    weights = np.asarray(weights, dtype=float)
    weights[elim] = 0.0
    if weights.sum() <= 0:
        return None
    weights = weights / weights.sum()
    all_samples = []
    all_weights = []
    best_w = -1.0
    best_samples = None
    for other in range(n):
        if other == elim or weights[other] <= 0:
            continue
        bottom_set = {elim, other}
        rest_set = set(range(n)) - bottom_set
        if len(rest_set) == 0:
            continue
        constraints = build_constraints(j, bottom_set, rest_set)
        samples = sample_feasible_points(n, constraints, n_samples=n_samples)
        if len(samples) == 0:
            continue
        w = float(weights[other])
        all_samples.append(np.vstack(samples))
        all_weights.append(np.full(len(samples), w))
        if w > best_w:
            best_w = w
            best_samples = np.vstack(samples)
    if len(all_samples) == 0:
        return None
    mat = np.vstack(all_samples)
    wts = np.concatenate(all_weights)
    lower = np.zeros(n)
    upper = np.zeros(n)
    if best_samples is None:
        point = np.average(mat, axis=0, weights=wts)
    else:
        point = np.mean(best_samples, axis=0)
    for i in range(n):
        qs = weighted_quantile(mat[:, i], [q_low, q_high], wts)
        lower[i] = qs[0]
        upper[i] = qs[1]
        if upper[i] < lower[i]:
            lower[i], upper[i] = upper[i], lower[i]
    return {
        'lower': lower,
        'upper': upper,
        'point': point,
        'feasible': True,
        'n_samples': int(len(mat)),
    }


def feasible_point_from_constraints(j, bottom_set, rest_set, n_samples=200):
    constraints = build_constraints(j, bottom_set, rest_set)
    if HAS_SCIPY:
        A_ub = np.zeros((len(constraints), len(j)))
        b_ub = np.zeros(len(constraints))
        for idx, (i, r, b) in enumerate(constraints):
            A_ub[idx, i] = 1.0
            A_ub[idx, r] = -1.0
            b_ub[idx] = b
        A_eq = np.ones((1, len(j)))
        b_eq = np.array([1.0])
        bounds = [(0.0, None)] * len(j)
        res = linprog(c=np.zeros(len(j)), A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                      bounds=bounds, method='highs')
        if res.success:
            return res.x
        return None
    samples = sample_feasible_points(len(j), constraints, n_samples=n_samples)
    if len(samples) == 0:
        return None
    return np.mean(np.vstack(samples), axis=0)


def feasible_point_within_bounds(j, bottom_set, rest_set, low, high, n_samples=400):
    constraints = build_constraints(j, bottom_set, rest_set)
    samples = sample_feasible_points(len(j), constraints, n_samples=n_samples)
    for s in samples:
        if np.all(s >= low - 1e-9) and np.all(s <= high + 1e-9):
            return s
    return None


def bottom2_loglik_grad(combined, elim_idx, temp_k):
    n = len(combined)
    if n < 2:
        return None, None
    e = int(elim_idx)
    w = np.exp(-temp_k * combined)
    W = w.sum()
    if W <= 0:
        return None, None
    p1 = w / W
    denom = W - w
    denom = np.clip(denom, 1e-12, None)
    A = p1 / denom
    S = A.sum()

    dA = np.zeros((n, n))
    for m in range(n):
        for j in range(n):
            if j == m:
                dp1 = (1.0 - p1[m]) / W
                dA[j, m] = dp1 / denom[m]
            else:
                dp1 = -p1[j] / W
                dA[j, m] = (dp1 * denom[j] - p1[j]) / (denom[j] ** 2)
    dS = dA.sum(axis=0)

    q2_e = p1[e] + w[e] * (S - A[e])
    if q2_e <= 0:
        return None, None
    dq2 = np.zeros(n)
    for m in range(n):
        dp1_e = ((1.0 if e == m else 0.0) - p1[e]) / W
        term = dp1_e
        if e == m:
            term += (S - A[e])
        term += w[e] * (dS[m] - dA[e, m])
        dq2[m] = term
    dL_dw = dq2 / q2_e
    grad_c = dL_dw * (-temp_k * w)
    return grad_c, np.log(q2_e)


def bottom2_other_weights(combined, elim_idx, temp_k):
    w = np.exp(-temp_k * combined)
    w[elim_idx] = 0.0
    s = w.sum()
    if s <= 0:
        return None
    return w / s


def plackett_luce_loglik_grad(combined, elim_idx, temp_k):
    if len(elim_idx) == 0:
        return None, None
    order = sorted(list(elim_idx), key=lambda i: combined[i])
    w = np.exp(-temp_k * combined)
    total = w.sum()
    if total <= 0:
        return None, None
    dL_dw = np.zeros_like(w)
    loglik = 0.0
    remaining = np.ones_like(w, dtype=bool)
    for e in order:
        if total <= 0 or w[e] <= 0:
            return None, None
        loglik += np.log(w[e]) - np.log(total)
        dL_dw[e] += 1.0 / w[e]
        dL_dw[remaining] -= 1.0 / total
        remaining[e] = False
        total -= w[e]
    grad_c = dL_dw * (-temp_k * w)
    return grad_c, loglik


def compute_interval_single_elim(j, elim_idx):
    n = len(j)
    c = W_JUDGE / (1.0 - W_JUDGE)
    d = c * (j[elim_idx] - j)
    d[elim_idx] = 0.0
    # active at p_e=0 are those with d_i >= 0
    active_mask = (d >= 0)
    active_mask[elim_idx] = False
    sum_d = d[active_mask].sum()
    count = int(active_mask.sum())
    s0 = sum_d
    feasible = s0 <= 1.0 + 1e-12
    if not feasible:
        return None
    # breakpoints where p_e + d_i becomes > 0
    b_list = []
    for i in range(n):
        if i == elim_idx:
            continue
        b = -d[i]
        if b > 0:
            b_list.append((b, d[i]))
    b_list.sort(key=lambda x: x[0])

    p_left = 0.0
    p_e_max = None
    idx = 0
    while True:
        # compute candidate in current segment [p_left, next_b]
        slope = 1.0 + count
        p_star = (1.0 - sum_d) / slope
        next_b = b_list[idx][0] if idx < len(b_list) else None
        if next_b is None or p_star <= next_b + 1e-12:
            p_e_max = max(p_star, 0.0)
            break
        # advance to next breakpoint
        p_left = next_b
        # add all entries with same breakpoint
        while idx < len(b_list) and abs(b_list[idx][0] - next_b) <= 1e-12:
            _, d_i = b_list[idx]
            sum_d += d_i
            count += 1
            idx += 1

    p_e_min = 0.0
    # lower bounds at p_e_min
    L = np.maximum(0.0, p_e_min + d)
    L[elim_idx] = p_e_min
    R = 1.0 - L.sum()
    if R < -1e-9:
        return None
    R = max(R, 0.0)
    # max bounds
    upper = L.copy()
    for i in range(n):
        if i == elim_idx:
            upper[i] = p_e_max
        else:
            upper[i] = L[i] + R
    # point estimate: use midpoint for p_e, distribute remainder by judge signal
    p_e_point = 0.5 * (p_e_min + p_e_max)
    Lp = np.maximum(0.0, p_e_point + d)
    Lp[elim_idx] = p_e_point
    Rp = 1.0 - Lp.sum()
    if Rp < 0:
        Rp = 0.0
    weights = j.copy()
    weights[elim_idx] = 0.0
    if weights.sum() <= 0:
        weights = np.ones_like(weights)
        weights[elim_idx] = 0.0
    weights_sum = weights.sum()
    p_point = Lp.copy()
    if weights_sum > 0:
        p_point += Rp * (weights / weights_sum)
    return {
        'lower': L,
        'upper': upper,
        'point': p_point,
        'p_e_max': p_e_max,
        'feasible': True,
    }


def build_events(df):
    events = []
    for (season, week), g in df.groupby(['season', 'week']):
        g = g.copy()
        method = 'rank' if season in RANK_SEASONS else 'percent'
        g = g[g['active'] == 1]
        g = g[g['judge_total'].notna()]
        if len(g) < 2:
            continue
        g = g.reset_index(drop=True)
        # elimination set
        elim_mask = (g['exit_week'] == week) & (g['status'] == 'eliminated')
        elim_idx = np.where(elim_mask.to_numpy())[0]
        if len(elim_idx) == 0:
            continue
        # withdrawals in same week -> skip for interval A
        withdrew = ((g['exit_week'] == week) & (g['status'] == 'withdrew')).any()
        j = judge_signal_for_group(g, method)
        events.append({
            'season': season,
            'week': week,
            'method': method,
            'group': g,
            'judge_signal': j,
            'elim_idx': elim_idx,
            'withdrew': withdrew,
            'week_id': int(g['week_id'].iloc[0]),
        })
    return events


def fit_latent_model(events, n_z, n_weeks, w_judge, temp_k, smooth_pairs, max_iters=MAX_ITERS, z_init=None, eta_init=None):
    z = np.zeros(n_z) if z_init is None else z_init.copy()
    eta = np.zeros(n_weeks) if eta_init is None else eta_init.copy()

    for it in range(1, max_iters + 1):
        grad_z = np.zeros_like(z)
        grad_eta = np.zeros_like(eta)
        loglik = 0.0
        used = 0

        for ev in events:
            g = ev['group']
            j = ev['judge_signal']
            z_idx = g['z_idx'].to_numpy()
            wid = ev['week_id']
            elim_idx = ev['elim_idx']
            season = ev['season']

            tau = float(np.exp(eta[wid]))
            u = tau * z[z_idx]
            p = softmax(u)
            combined = w_judge * j + (1.0 - w_judge) * p

            if season >= 28 and len(elim_idx) == 1:
                grad_c, ll = bottom2_loglik_grad(combined, elim_idx[0], temp_k)
                if grad_c is None:
                    continue
                used += 1
                loglik += ll
                dL_dc = grad_c
            elif len(elim_idx) > 1:
                grad_c, ll = plackett_luce_loglik_grad(combined, elim_idx, temp_k)
                if grad_c is None:
                    continue
                used += 1
                loglik += ll
                dL_dc = grad_c
            else:
                v = -temp_k * combined
                q = softmax(v)
                mask = np.zeros_like(q)
                mask[elim_idx] = 1.0
                s = float((q * mask).sum())
                if s <= 0:
                    continue
                used += 1
                loglik += np.log(s)
                g_vec = mask / s
                qdotg = float((q * g_vec).sum())
                dL_dv = q * (g_vec - qdotg)
                dL_dc = -temp_k * dL_dv

            dL_dp = (1.0 - w_judge) * dL_dc
            h = dL_dp
            hdotp = float((p * h).sum())
            dL_du = p * (h - hdotp)
            grad_z[z_idx] += tau * dL_du
            grad_eta[wid] += float((z[z_idx] * dL_du).sum()) * tau

        # L2 regularization
        grad_z -= L2 * z
        grad_eta -= L2 * eta

        # smoothness penalty across weeks
        for a, b in smooth_pairs:
            diff = z[a] - z[b]
            grad_z[a] -= 2.0 * SMOOTH_LAMBDA * diff
            grad_z[b] += 2.0 * SMOOTH_LAMBDA * diff

        z += LR * grad_z
        eta += LR * grad_eta

        # center to avoid drift
        z -= z.mean()
        eta -= eta.mean()

        if it % 50 == 0 and max_iters >= 50:
            print(f'iter {it:03d} loglik={loglik:.3f} used={used}')

    return z, eta


def evaluate_consistency_B(events, z, eta, w_judge, temp_k):
    rows = []
    for ev in events:
        g = ev['group']
        j = ev['judge_signal']
        z_idx = g['z_idx'].to_numpy()
        wid = ev['week_id']
        season = ev['season']
        elim_idx = ev['elim_idx']
        tau = float(np.exp(eta[wid]))
        p = softmax(tau * z[z_idx])
        combined = w_judge * j + (1.0 - w_judge) * p
        k = len(elim_idx)
        bottom_k = 2 if (season >= 28 and k == 1) else k
        order = np.argsort(combined)
        bottom = set(order[:bottom_k])
        consistent = all(i in bottom for i in elim_idx)
        rows.append(consistent)
    return float(np.mean(rows)) if rows else np.nan


def sensitivity_grid(events, n_z, n_weeks, smooth_pairs):
    w_values = np.array([0.3, 0.5, 0.7], dtype=float)
    k_values = np.array([2, 10, 20], dtype=float)
    w_rows = []
    for w in w_values:
        z, eta = fit_latent_model(events, n_z, n_weeks, w, TEMP_K, smooth_pairs, max_iters=GRID_ITERS)
        cons = evaluate_consistency_B(events, z, eta, w, TEMP_K)
        w_rows.append({'W_JUDGE': w, 'consistency_B': cons})
    k_rows = []
    for k in k_values:
        z, eta = fit_latent_model(events, n_z, n_weeks, W_JUDGE, k, smooth_pairs, max_iters=GRID_ITERS)
        cons = evaluate_consistency_B(events, z, eta, W_JUDGE, k)
        k_rows.append({'TEMP_K': k, 'consistency_B': cons})
    return pd.DataFrame(w_rows), pd.DataFrame(k_rows)


def loo_week_cv_once(events, n_z, n_weeks, w_values, k_values, smooth_pairs, seed):
    rng = np.random.default_rng(seed)
    full_indices = list(range(len(events)))
    event_indices = full_indices
    if len(event_indices) > LOO_SAMPLE_WEEKS:
        event_indices = list(rng.choice(event_indices, size=LOO_SAMPLE_WEEKS, replace=False))
        event_indices.sort()
    loo_w_rows = []
    loo_k_rows = []

    for w in w_values:
        z_full, eta_full = fit_latent_model(events, n_z, n_weeks, w, TEMP_K, smooth_pairs, max_iters=GRID_ITERS)
        scores = []
        for hold in event_indices:
            train_idx = [i for i in full_indices if i != hold]
            train_events = [events[i] for i in train_idx]
            z, eta = fit_latent_model(train_events, n_z, n_weeks, w, TEMP_K, smooth_pairs, max_iters=LOO_ITERS,
                                       z_init=z_full, eta_init=eta_full)
            scores.append(evaluate_consistency_B([events[hold]], z, eta, w, TEMP_K))
        loo_w_rows.append({'W_JUDGE': w, 'loo_consistency_B': float(np.mean(scores))})

    for k in k_values:
        z_full, eta_full = fit_latent_model(events, n_z, n_weeks, W_JUDGE, k, smooth_pairs, max_iters=GRID_ITERS)
        scores = []
        for hold in event_indices:
            train_idx = [i for i in full_indices if i != hold]
            train_events = [events[i] for i in train_idx]
            z, eta = fit_latent_model(train_events, n_z, n_weeks, W_JUDGE, k, smooth_pairs, max_iters=LOO_ITERS,
                                       z_init=z_full, eta_init=eta_full)
            scores.append(evaluate_consistency_B([events[hold]], z, eta, W_JUDGE, k))
        loo_k_rows.append({'TEMP_K': k, 'loo_consistency_B': float(np.mean(scores))})

    return pd.DataFrame(loo_w_rows), pd.DataFrame(loo_k_rows)


def loo_week_cv_repeated(events, n_z, n_weeks, w_values, k_values, smooth_pairs, repeats=3):
    all_w = []
    all_k = []
    for r in range(repeats):
        df_w, df_k = loo_week_cv_once(events, n_z, n_weeks, w_values, k_values, smooth_pairs, SEED + 100 * r)
        df_w['repeat'] = r
        df_k['repeat'] = r
        all_w.append(df_w)
        all_k.append(df_k)
    w_all = pd.concat(all_w, ignore_index=True)
    k_all = pd.concat(all_k, ignore_index=True)
    w_stats = w_all.groupby('W_JUDGE')['loo_consistency_B'].agg(['mean', 'std']).reset_index()
    k_stats = k_all.groupby('TEMP_K')['loo_consistency_B'].agg(['mean', 'std']).reset_index()
    w_stats.rename(columns={'mean': 'loo_consistency_mean', 'std': 'loo_consistency_std'}, inplace=True)
    k_stats.rename(columns={'mean': 'loo_consistency_mean', 'std': 'loo_consistency_std'}, inplace=True)
    return w_all, k_all, w_stats, k_stats


def smooth_bounds(g, p_a_low, p_a_high, p_b, prev_p_map, delta_smooth, delta_start,
                  conflict_prev_keys, conflict_init_keys):
    p_a_low_s = p_a_low.copy()
    p_a_high_s = p_a_high.copy()
    smooth_total = 0
    for i, row in g.iterrows():
        key_prev = (int(row['contestant_id']), int(row['week']) - 1)
        if key_prev in prev_p_map:
            p_prev = prev_p_map[key_prev]
            lo0, hi0 = p_a_low_s[i], p_a_high_s[i]
            lo1 = max(lo0, p_prev - delta_smooth)
            hi1 = min(hi0, p_prev + delta_smooth)
            if lo1 <= hi1:
                p_a_low_s[i], p_a_high_s[i] = lo1, hi1
            else:
                conflict_prev_keys.add((int(row['contestant_id']), int(row['week'])))
        else:
            lo0, hi0 = p_a_low_s[i], p_a_high_s[i]
            lo1 = max(lo0, p_b[i] - delta_start)
            hi1 = min(hi0, p_b[i] + delta_start)
            if lo1 <= hi1:
                p_a_low_s[i], p_a_high_s[i] = lo1, hi1
            else:
                conflict_init_keys.add((int(row['contestant_id']), int(row['week'])))
        p_a_low_s[i] = max(p_a_low_s[i], 0.0)
        p_a_high_s[i] = min(p_a_high_s[i], 1.0)
        smooth_total += 1
    return p_a_low_s, p_a_high_s, smooth_total


def delta_grid(events, pre, delta_list, delta_start_list, prev_p_map):
    rows = []
    for delta_smooth, delta_start in zip(delta_list, delta_start_list):
        feasible_rows = 0
        total_rows = 0
        constraint_hits = 0
        conflict_prev = 0
        conflict_init = 0
        widths = []
        for ev, pre_ev in zip(events, pre):
            g = ev['group']
            j = ev['judge_signal']
            elim_idx = ev['elim_idx']
            season = ev['season']
            if ev['withdrew']:
                continue
            res = None
            if season >= 28 and len(elim_idx) == 1:
                weights = bottom2_other_weights(pre_ev['combined_b'], elim_idx[0], TEMP_K)
                res = interval_bounds_bottom2_credible(j, elim_idx[0], weights)
            elif len(elim_idx) == 1:
                res = compute_interval_single_elim(j, elim_idx[0])
            elif len(elim_idx) > 1:
                res = interval_bounds_multi(j, elim_idx, n_samples=120)
            if res is None:
                continue
            p_a_low = res['lower']
            p_a_high = res['upper']
            conflict_prev_keys = set()
            conflict_init_keys = set()
            p_a_low_s, p_a_high_s, smooth_total = smooth_bounds(
                g, p_a_low, p_a_high, pre_ev['p_b'], prev_p_map,
                delta_smooth, delta_start, conflict_prev_keys, conflict_init_keys
            )
            conflict_prev += len(conflict_prev_keys)
            conflict_init += len(conflict_init_keys)
            if p_a_low_s.sum() <= 1.0 + 1e-6 and p_a_high_s.sum() >= 1.0 - 1e-6:
                feasible_rows += 1
                widths.extend((p_a_high_s - p_a_low_s).clip(min=0.0).tolist())
                point = res.get('point')
                if point is None:
                    point = 0.5 * (p_a_low_s + p_a_high_s)
                if season < 28 and len(elim_idx) == 1:
                    bottom_set = {int(elim_idx[0])}
                    rest_set = set(range(len(g))) - bottom_set
                    cand = feasible_point_within_bounds(j, bottom_set, rest_set, p_a_low_s, p_a_high_s)
                    if cand is not None:
                        point = cand
                elif len(elim_idx) > 1:
                    bottom_set = set(int(x) for x in elim_idx)
                    rest_set = set(range(len(g))) - bottom_set
                    cand = feasible_point_within_bounds(j, bottom_set, rest_set, p_a_low_s, p_a_high_s)
                    if cand is not None:
                        point = cand
                combined_a = W_JUDGE * j + (1.0 - W_JUDGE) * point
                k = len(elim_idx)
                bottom_k = 2 if (season >= 28 and k == 1) else k
                order_a = np.argsort(combined_a)
                bottom_a = set(order_a[:bottom_k])
                if all(i in bottom_a for i in elim_idx):
                    constraint_hits += 1
            total_rows += 1
        avg_width = float(np.mean(widths)) if len(widths) > 0 else np.nan
        med_width = float(np.median(widths)) if len(widths) > 0 else np.nan
        conflict_rate = (conflict_prev + conflict_init) / max(total_rows, 1)
        rows.append({
            'delta_smooth': delta_smooth,
            'delta_start': delta_start,
            'avg_width': avg_width,
            'median_width': med_width,
            'feasible_rate': feasible_rows / max(total_rows, 1),
            'constraint_satisfaction': constraint_hits / max(feasible_rows, 1),
            'smooth_conflict_rate': conflict_rate,
        })
    return pd.DataFrame(rows)


def main():
    df = pd.read_csv(DATA_PATH)
    df['contestant_key'] = df['season'].astype(str) + '|' + df['celebrity_name']
    df['week_key'] = df['season'].astype(str) + '|' + df['week'].astype(str)

    # id maps
    contestant_ids = {cid: i for i, cid in enumerate(sorted(df['contestant_key'].unique()))}
    week_ids = {wid: i for i, wid in enumerate(sorted(df['week_key'].unique()))}
    df['contestant_id'] = df['contestant_key'].map(contestant_ids)
    df['week_id'] = df['week_key'].map(week_ids)

    # z-index for dynamic popularity (active weeks only)
    active_mask = (df['active'] == 1) & (df['judge_total'].notna())
    df['z_idx'] = -1
    z_keys = df.loc[active_mask, ['contestant_id', 'week']].astype(int).astype(str).agg('|'.join, axis=1)
    z_map = {k: i for i, k in enumerate(z_keys.unique())}
    df.loc[active_mask, 'z_idx'] = z_keys.map(z_map).values
    n_z = len(z_map)

    # smoothness pairs across consecutive weeks (within contestant)
    smooth_pairs = []
    for cid, g in df.loc[active_mask].groupby('contestant_id'):
        g = g.sort_values('week')
        prev_idx = None
        prev_week = None
        for _, row in g.iterrows():
            w = int(row['week'])
            z_idx = int(row['z_idx'])
            if prev_idx is not None and w - prev_week == 1:
                smooth_pairs.append((z_idx, prev_idx))
            prev_idx = z_idx
            prev_week = w

    # build events
    events = build_events(df)
    events = sorted(events, key=lambda e: (e['season'], e['week']))

    # fit model B (dynamic popularity)
    n_weeks = len(week_ids)
    z, eta = fit_latent_model(events, n_z, n_weeks, W_JUDGE, TEMP_K, smooth_pairs, MAX_ITERS)

    # precompute Model B per-week estimates
    b_rows = []
    pre = []
    for ev in events:
        g = ev['group']
        z_idx = g['z_idx'].to_numpy()
        wid = ev['week_id']
        tau = float(np.exp(eta[wid]))
        p_b = softmax(tau * z[z_idx])
        combined_b = W_JUDGE * ev['judge_signal'] + (1.0 - W_JUDGE) * p_b
        pre.append({'p_b': p_b, 'combined_b': combined_b})
        for pos, row in g.iterrows():
            b_rows.append({
                'season': int(row['season']),
                'contestant_id': int(row['contestant_id']),
                'week': int(row['week']),
                'p_B': float(p_b[pos]),
            })
    b_df = pd.DataFrame(b_rows).sort_values(['season', 'contestant_id', 'week'])
    diffs = b_df.groupby(['season', 'contestant_id'])['p_B'].diff().abs().dropna()
    delta_smooth = float(diffs.quantile(0.9)) if len(diffs) > 0 else DELTA_SMOOTH
    delta_smooth = max(delta_smooth, 0.01)
    delta_start = float(diffs.quantile(0.95)) if len(diffs) > 0 else max(delta_smooth, 0.02)
    delta_start = max(delta_start, delta_smooth)

    # compute per-week estimates
    records = []
    consistency_rows = []
    prev_p_map = {}
    smooth_conflicts = 0
    smooth_conflicts_prev = 0
    smooth_conflicts_init = 0
    smooth_total = 0
    conflict_keys = set()
    conflict_init_keys = set()
    for ev, pre_ev in zip(events, pre):
        g = ev['group'].copy()
        j = ev['judge_signal']
        z_idx = g['z_idx'].to_numpy()
        wid = ev['week_id']
        elim_idx = ev['elim_idx']
        method = ev['method']
        season = ev['season']

        # model B (precomputed)
        p_b = pre_ev['p_b']
        combined_b = pre_ev['combined_b']

        # model A (intervals)
        p_a_low = np.full(len(g), np.nan)
        p_a_high = np.full(len(g), np.nan)
        p_a_point = np.full(len(g), np.nan)
        feasible = False
        if not ev['withdrew']:
            res = None
            if season >= 28 and len(elim_idx) == 1:
                weights = bottom2_other_weights(combined_b, elim_idx[0], TEMP_K)
                res = interval_bounds_bottom2_credible(j, elim_idx[0], weights)
            elif len(elim_idx) == 1:
                res = compute_interval_single_elim(j, elim_idx[0])
            elif len(elim_idx) > 1:
                res = interval_bounds_multi(j, elim_idx, n_samples=200)
            if res is not None:
                feasible = True
                p_a_low = res['lower']
                p_a_high = res['upper']
                point = res.get('point')
                if point is None:
                    point = 0.5 * (p_a_low + p_a_high)
                local_prev_keys = set()
                local_init_keys = set()
                p_a_low_s, p_a_high_s, smooth_cnt = smooth_bounds(
                    g, p_a_low, p_a_high, p_b, prev_p_map,
                    delta_smooth, delta_start, local_prev_keys, local_init_keys
                )
                smooth_conflicts_prev += len(local_prev_keys)
                smooth_conflicts_init += len(local_init_keys)
                smooth_conflicts += len(local_prev_keys) + len(local_init_keys)
                conflict_keys |= local_prev_keys
                conflict_init_keys |= local_init_keys
                smooth_total += smooth_cnt
                if p_a_low_s.sum() <= 1.0 + 1e-6 and p_a_high_s.sum() >= 1.0 - 1e-6:
                    p_a_low = p_a_low_s
                    p_a_high = p_a_high_s
                    if season < 28 and len(elim_idx) == 1:
                        bottom_set = {int(elim_idx[0])}
                        rest_set = set(range(len(g))) - bottom_set
                        cand = feasible_point_within_bounds(j, bottom_set, rest_set, p_a_low, p_a_high)
                        if cand is not None:
                            point = cand
                        else:
                            p_proj = project_to_box_simplex(p_a_low, p_a_high, point)
                            if p_proj is not None:
                                point = p_proj
                    elif len(elim_idx) > 1:
                        bottom_set = set(int(x) for x in elim_idx)
                        rest_set = set(range(len(g))) - bottom_set
                        cand = feasible_point_within_bounds(j, bottom_set, rest_set, p_a_low, p_a_high)
                        if cand is not None:
                            point = cand
                        else:
                            p_proj = project_to_box_simplex(p_a_low, p_a_high, point)
                            if p_proj is not None:
                                point = p_proj
                    else:
                        p_proj = project_to_box_simplex(p_a_low, p_a_high, point)
                        if p_proj is not None:
                            point = p_proj
                p_a_point = point
        combined_a = W_JUDGE * j + (1.0 - W_JUDGE) * p_a_point

        # consistency check
        # for multi-elim, check if all eliminated in bottom k
        k = len(elim_idx)
        bottom_k = 2 if (season >= 28 and k == 1) else k
        order_b = np.argsort(combined_b)
        bottom_b = set(order_b[:bottom_k])
        consistent_b = all(i in bottom_b for i in elim_idx)
        if feasible:
            order_a = np.argsort(combined_a)
            bottom_a = set(order_a[:bottom_k])
            constraint_satisfied_a = all(i in bottom_a for i in elim_idx)
        else:
            constraint_satisfied_a = np.nan

        consistency_rows.append({
            'season': int(g['season'].iloc[0]),
            'week': int(g['week'].iloc[0]),
            'method': method,
            'n_active': len(g),
            'n_elim': k,
            'constraint_satisfied_A': constraint_satisfied_a,
            'consistency_B': consistent_b,
            'A_feasible': feasible,
            'withdrew_week': bool(ev['withdrew']),
        })

        for pos, row in g.iterrows():
            key = (int(row['contestant_id']), int(row['week']))
            conflict_prev = 1 if key in conflict_keys else 0
            conflict_init = 1 if key in conflict_init_keys else 0
            conflict_flag = 1 if (conflict_prev or conflict_init) else 0
            rec = {
                'season': int(row['season']),
                'week': int(row['week']),
                'celebrity_name': row['celebrity_name'],
                'contestant_id': int(row['contestant_id']),
                'method': method,
                'judge_total': float(row['judge_total']),
                'judge_signal': float(j[pos]),
                'elim': int(pos in elim_idx),
                'p_A_low': float(p_a_low[pos]) if not np.isnan(p_a_low).all() else np.nan,
                'p_A_high': float(p_a_high[pos]) if not np.isnan(p_a_high).all() else np.nan,
                'p_A_point': float(p_a_point[pos]) if not np.isnan(p_a_point).all() else np.nan,
                'p_B': float(p_b[pos]),
                'p_B_rel': float(p_b[pos]) * len(g),
                'n_active': int(len(g)),
                'smooth_conflict': int(conflict_flag),
                'smooth_conflict_prev': int(conflict_prev),
                'smooth_conflict_init': int(conflict_init),
                'combined_A': float(combined_a[pos]) if not np.isnan(combined_a).all() else np.nan,
                'combined_B': float(combined_b[pos]),
            }
            records.append(rec)
            prev_p_map[(int(row['contestant_id']), int(row['week']))] = float(p_b[pos])

    fan_df = pd.DataFrame(records)
    cons_df = pd.DataFrame(consistency_rows)

    # summary tables
    summary = []
    mask = cons_df['A_feasible'] == True
    feasibility_rate = cons_df['A_feasible'].mean()
    feasibility_non_withdrew = cons_df.loc[~cons_df['withdrew_week'], 'A_feasible'].mean()
    constraint_rate = cons_df.loc[mask, 'constraint_satisfied_A'].mean()
    conflict_rate = (smooth_conflicts / smooth_total) if smooth_total > 0 else 0.0
    conflict_prev_rate = (smooth_conflicts_prev / smooth_total) if smooth_total > 0 else 0.0
    conflict_init_rate = (smooth_conflicts_init / smooth_total) if smooth_total > 0 else 0.0
    summary.append({
        'model': 'A_feasibility',
        'metric': 'feasibility_rate',
        'value': feasibility_rate,
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_feasibility',
        'metric': 'feasibility_non_withdrew',
        'value': feasibility_non_withdrew,
        'n_weeks_used': int((~cons_df['withdrew_week']).sum()),
    })
    summary.append({
        'model': 'A_constraint',
        'metric': 'constraint_satisfaction',
        'value': constraint_rate,
        'n_weeks_used': int(mask.sum()),
    })
    summary.append({
        'model': 'B',
        'metric': 'consistency_rate',
        'value': cons_df['consistency_B'].mean(),
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_smooth',
        'metric': 'delta_smooth',
        'value': delta_smooth,
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_smooth',
        'metric': 'delta_start',
        'value': delta_start,
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_smooth',
        'metric': 'smooth_conflict_rate',
        'value': conflict_rate,
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_smooth',
        'metric': 'smooth_conflict_prev_rate',
        'value': conflict_prev_rate,
        'n_weeks_used': int(len(cons_df)),
    })
    summary.append({
        'model': 'A_smooth',
        'metric': 'smooth_conflict_init_rate',
        'value': conflict_init_rate,
        'n_weeks_used': int(len(cons_df)),
    })

    # uncertainty stats for A
    if not fan_df['p_A_low'].isna().all():
        fan_df['A_width'] = (fan_df['p_A_high'] - fan_df['p_A_low']).clip(lower=0.0)
        summary.append({
            'model': 'A_interval',
            'metric': 'avg_width',
            'value': float(fan_df['A_width'].mean()),
            'n_weeks_used': int(mask.sum()),
        })
        summary.append({
            'model': 'A_interval',
            'metric': 'median_width',
            'value': float(fan_df['A_width'].median()),
            'n_weeks_used': int(mask.sum()),
        })

    # entropy for B
    ent_rows = []
    for (season, week), g in fan_df.groupby(['season', 'week']):
        p = g['p_B'].to_numpy()
        ent = -np.sum(p * np.log(np.clip(p, 1e-12, 1.0)))
        ent_rows.append({'season': season, 'week': week, 'entropy_B': ent})
    ent_df = pd.DataFrame(ent_rows)
    summary.append({
        'model': 'B_entropy',
        'metric': 'avg_entropy',
        'value': float(ent_df['entropy_B'].mean()),
        'n_weeks_used': int(len(ent_df)),
    })

    summary_df = pd.DataFrame(summary)
    safe_to_csv(summary_df, RESULTS_DIR / 'summary_tables.csv')
    safe_to_csv(fan_df, RESULTS_DIR / 'fan_vote_estimates.csv')
    safe_to_csv(cons_df, RESULTS_DIR / 'consistency_by_week.csv')
    safe_to_csv(ent_df, RESULTS_DIR / 'entropy_by_week.csv')

    # figures
    # Fig1: interval width distribution
    if 'A_width' in fan_df:
        plt.figure(figsize=(6,4))
        fan_df['A_width'].dropna().hist(bins=30, color='#4c78a8', alpha=0.8)
        plt.title('Model A: Interval Width Distribution')
        plt.xlabel('Width')
        plt.ylabel('Count')
        plt.tight_layout()
        plt.savefig(FIG_DIR / 'Fig1_interval_width.png', dpi=300)
        plt.savefig(FIG_DIR / 'Fig1_interval_width.pdf')
        plt.close()

        # group widths: risk / near-bottom / safe
        fan_df['width_group'] = 'safe'
        for (season, week), g in fan_df.groupby(['season', 'week']):
            idx = g.index.to_numpy()
            risk_idx = set(g.index[g['elim'] == 1])
            if season >= 28 and len(g) >= 2:
                order = np.argsort(g['combined_B'].to_numpy())
                bottom2 = set(idx[order[:2]])
                risk_idx |= bottom2
            judge_order = np.argsort(g['judge_signal'].to_numpy())
            cutoff = int(np.ceil(0.3 * len(g)))
            near_idx = set(idx[judge_order[:cutoff]]) - risk_idx
            fan_df.loc[list(risk_idx), 'width_group'] = 'risk'
            fan_df.loc[list(near_idx), 'width_group'] = 'near_bottom'

        plt.figure(figsize=(6,4))
        groups = ['risk', 'near_bottom', 'safe']
        data = [fan_df.loc[fan_df['width_group'] == g, 'A_width'].dropna().values for g in groups]
        plt.boxplot(data, tick_labels=groups, showfliers=False)
        plt.title('Model A: Interval Width by Risk Group')
        plt.ylabel('Width')
        plt.tight_layout()
        plt.savefig(FIG_DIR / 'Fig4_width_by_group.png', dpi=300)
        plt.savefig(FIG_DIR / 'Fig4_width_by_group.pdf')
        plt.close()

        width_by_week = fan_df.groupby('week')['A_width'].mean().reset_index()
        plt.figure(figsize=(6,4))
        plt.plot(width_by_week['week'], width_by_week['A_width'], marker='o')
        plt.title('Model A: Mean Interval Width by Week')
        plt.xlabel('Week')
        plt.ylabel('Mean Width')
        plt.tight_layout()
        plt.savefig(FIG_DIR / 'Fig5_width_by_week.png', dpi=300)
        plt.savefig(FIG_DIR / 'Fig5_width_by_week.pdf')
        plt.close()

    # Fig2: heatmaps by season/week
    cons_pivot_a = cons_df.pivot_table(index='season', columns='week', values='constraint_satisfied_A').astype(float)
    cons_pivot_b = cons_df.pivot_table(index='season', columns='week', values='consistency_B').astype(float)
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
    im_a = axes[0].imshow(cons_pivot_a.values, aspect='auto', origin='lower', vmin=0, vmax=1, cmap='viridis')
    axes[0].set_title('Model A: Constraint Satisfaction')
    axes[0].set_xlabel('Week')
    axes[0].set_ylabel('Season')
    axes[0].set_xticks(np.arange(len(cons_pivot_a.columns)))
    axes[0].set_xticklabels(cons_pivot_a.columns.astype(int), rotation=90)
    axes[0].set_yticks(np.arange(len(cons_pivot_a.index)))
    axes[0].set_yticklabels(cons_pivot_a.index.astype(int))
    fig.colorbar(im_a, ax=axes[0], fraction=0.046, pad=0.04)

    im_b = axes[1].imshow(cons_pivot_b.values, aspect='auto', origin='lower', vmin=0, vmax=1, cmap='viridis')
    axes[1].set_title('Model B: Consistency')
    axes[1].set_xlabel('Week')
    axes[1].set_xticks(np.arange(len(cons_pivot_b.columns)))
    axes[1].set_xticklabels(cons_pivot_b.columns.astype(int), rotation=90)
    axes[1].set_yticks(np.arange(len(cons_pivot_b.index)))
    axes[1].set_yticklabels(cons_pivot_b.index.astype(int))
    fig.colorbar(im_b, ax=axes[1], fraction=0.046, pad=0.04)

    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig2_consistency_by_season.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig2_consistency_by_season.pdf')
    plt.close()

    # Fig3: judge vs fan (Model B) using relative share, split by method
    sample = fan_df.sample(min(3000, len(fan_df)), random_state=SEED)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, method in zip(axes, ['percent', 'rank']):
        sub = sample[sample['method'] == method]
        ax.scatter(sub['judge_signal'], sub['p_B_rel'], alpha=0.35, s=10, color='#f58518')
        # binned mean curve
        if len(sub) > 0:
            df_bin = sub[['judge_signal', 'p_B_rel']].copy()
            df_bin['bin'] = pd.qcut(df_bin['judge_signal'], q=10, duplicates='drop')
            grouped = df_bin.groupby('bin', observed=True)
            mean_line = grouped[['judge_signal', 'p_B_rel']].mean().sort_values('judge_signal')
            q10 = grouped['p_B_rel'].quantile(0.1).values
            q90 = grouped['p_B_rel'].quantile(0.9).values
            x_line = mean_line['judge_signal'].values
            ax.plot(x_line, mean_line['p_B_rel'].values, color='black', linewidth=1.5)
            ax.fill_between(x_line, q10, q90, color='black', alpha=0.12)
        ax.set_title(f'Method: {method}')
        ax.set_xlabel('Judge Signal')
    axes[0].set_ylabel('Relative Fan Share (n_active * p)')
    plt.suptitle('Model B: Relative Fan Share vs Judge Signal')
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig3_fan_vs_judge.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig3_fan_vs_judge.pdf')
    plt.close()

    # sensitivity grids
    w_sens, k_sens = sensitivity_grid(events, n_z, n_weeks, smooth_pairs)
    safe_to_csv(w_sens, RESULTS_DIR / 'sensitivity_W.csv')
    safe_to_csv(k_sens, RESULTS_DIR / 'sensitivity_TEMP_K.csv')

    plt.figure(figsize=(6,4))
    plt.plot(w_sens['W_JUDGE'], w_sens['consistency_B'], marker='o')
    plt.title('Sensitivity: Consistency_B vs W_JUDGE')
    plt.xlabel('W_JUDGE')
    plt.ylabel('Consistency_B')
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig6_sensitivity_W.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig6_sensitivity_W.pdf')
    plt.close()

    plt.figure(figsize=(6,4))
    plt.plot(k_sens['TEMP_K'], k_sens['consistency_B'], marker='o')
    plt.title('Sensitivity: Consistency_B vs TEMP_K')
    plt.xlabel('TEMP_K')
    plt.ylabel('Consistency_B')
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig7_sensitivity_TEMP_K.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig7_sensitivity_TEMP_K.pdf')
    plt.close()

    # LOO-week cross-validation for W and TEMP_K
    loo_w_values = np.array([0.3, 0.5, 0.7])
    loo_k_values = np.array([2, 10, 20], dtype=float)
    loo_w_all, loo_k_all, loo_w_stats, loo_k_stats = loo_week_cv_repeated(
        events, n_z, n_weeks, loo_w_values, loo_k_values, smooth_pairs, repeats=LOO_REPEATS
    )
    safe_to_csv(loo_w_all, RESULTS_DIR / 'loo_W.csv')
    safe_to_csv(loo_k_all, RESULTS_DIR / 'loo_TEMP_K.csv')
    safe_to_csv(loo_w_stats, RESULTS_DIR / 'loo_W_stats.csv')
    safe_to_csv(loo_k_stats, RESULTS_DIR / 'loo_TEMP_K_stats.csv')

    plt.figure(figsize=(6,4))
    plt.errorbar(loo_w_stats['W_JUDGE'], loo_w_stats['loo_consistency_mean'],
                 yerr=loo_w_stats['loo_consistency_std'], marker='o', capsize=3)
    plt.title('LOO-Week: Consistency_B vs W_JUDGE')
    plt.xlabel('W_JUDGE')
    plt.ylabel('LOO Consistency_B (mean±std)')
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig8_loo_W.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig8_loo_W.pdf')
    plt.close()

    plt.figure(figsize=(6,4))
    plt.errorbar(loo_k_stats['TEMP_K'], loo_k_stats['loo_consistency_mean'],
                 yerr=loo_k_stats['loo_consistency_std'], marker='o', capsize=3)
    plt.title('LOO-Week: Consistency_B vs TEMP_K')
    plt.xlabel('TEMP_K')
    plt.ylabel('LOO Consistency_B (mean±std)')
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig9_loo_TEMP_K.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig9_loo_TEMP_K.pdf')
    plt.close()

    # delta grid for smoothing trade-off
    delta_factors = np.array([0.6, 0.8, 1.0, 1.2, 1.4])
    delta_list = delta_smooth * delta_factors
    delta_start_list = delta_start * delta_factors
    delta_df = delta_grid(events, pre, delta_list, delta_start_list, prev_p_map)
    safe_to_csv(delta_df, RESULTS_DIR / 'delta_grid.csv')

    # Pareto-style trade-off plot
    plt.figure(figsize=(6,4))
    sc = plt.scatter(delta_df['avg_width'], delta_df['constraint_satisfaction'],
                     c=delta_df['smooth_conflict_rate'], s=60, cmap='viridis', edgecolors='k')
    # mark current delta
    idx_elbow = int(np.argmin(np.abs(delta_df['delta_smooth'] - delta_smooth)))
    plt.scatter(delta_df.loc[idx_elbow, 'avg_width'], delta_df.loc[idx_elbow, 'constraint_satisfaction'],
                marker='*', s=160, color='red', label='chosen δ')
    plt.colorbar(sc, label='smooth_conflict_rate')
    plt.title('Delta Pareto Trade-off')
    plt.xlabel('avg_width')
    plt.ylabel('constraint_satisfaction')
    plt.ylim(0, 1)
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / 'Fig10_delta_tradeoff.png', dpi=300)
    plt.savefig(FIG_DIR / 'Fig10_delta_tradeoff.pdf')
    plt.close()

    # model report
    report_path = ROOT / 'model_report.md'
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('# Model Report (A+B)\n\n')
        f.write('## Methods\n')
        f.write('- Model A: interval inference using linear constraints + temporal smoothing bounds based on previous-week B estimates.\n')
        f.write('- Model B: dynamic popularity z_{i,t} with smoothness penalty and per-week temperature tau_t (softmax).\n')
        f.write(f'- Rank seasons: {sorted(RANK_SEASONS)}; percent seasons: others.\n')
        f.write(f'- Combined score uses equal weight W={W_JUDGE:.2f}.\n')
        f.write('\n## Key Outputs\n')
        f.write('- results/task1/fan_vote_estimates.csv\n')
        f.write('- results/task1/summary_tables.csv\n')
        f.write('- results/task1/consistency_by_week.csv\n')
        f.write('- results/task1/sensitivity_W.csv, results/task1/sensitivity_TEMP_K.csv\n')
        f.write('- results/task1/loo_W.csv, results/task1/loo_TEMP_K.csv\n')
        f.write('- results/task1/loo_W_stats.csv, results/task1/loo_TEMP_K_stats.csv\n')
        f.write('- results/task1/delta_grid.csv\n')
        f.write('- figures/task1/Fig1_interval_width.*, Fig2_consistency_by_season.*, Fig3_fan_vs_judge.*\n')
        f.write('- figures/task1/Fig4_width_by_group.*, Fig5_width_by_week.*\n')
        f.write('- figures/task1/Fig6_sensitivity_W.*, Fig7_sensitivity_TEMP_K.*\n')
        f.write('- figures/task1/Fig8_loo_W.*, Fig9_loo_TEMP_K.*\n')
        f.write('- figures/task1/Fig10_delta_tradeoff.*\n')
        f.write('\n## Notes & Assumptions\n')
        f.write('- For seasons 28+, elimination is modeled as being in the bottom two (judge-save).\n')
        f.write('- Judge signal is standardized within week and then softmaxed (temperature TEMP_JUDGE) for both rank and percent methods.\n')
        f.write('- Model A intervals handle multi-elimination by bottom-k constraints; season 28+ single-elim uses credible intervals (weighted samples).\n')
        f.write('- Model A adds cross-week smoothness bounds: |p_{i,t}-p_{i,t-1}^{(B)}| <= delta.\n')
        f.write('- Model B uses dynamic popularity z_{i,t} with smoothness penalty; judge signal only enters combined score.\n')
        f.write('- Week effect is modeled as temperature tau_t on the softmax (concentration), not additive shift.\n')
        f.write(f'- LOO-week uses a random subset of {LOO_SAMPLE_WEEKS} weeks and {LOO_REPEATS} repeats for speed.\n')
        f.write('- If SciPy is unavailable, interval bounds are approximated via sampling.\n')
        f.write('- Rank-combination seasons use rank-based scores then softmax for judge signal.\n')
        f.write('- Multi-elimination weeks use Plackett-Luce (without replacement) likelihood.\n')
        f.write('- delta_smooth is set to the 90th percentile of |p_B(t)-p_B(t-1)| (data-driven).\n')
        f.write('- delta_start is set to the 95th percentile of |p_B(t)-p_B(t-1)| (data-driven).\n')
        f.write(f'- Current delta_smooth = {delta_smooth:.4f}; delta_start = {delta_start:.4f}.\n')
        f.write(f'- TEMP_JUDGE = {TEMP_JUDGE:.2f}.\n')
        f.write(f'- smooth_conflict_rate = {conflict_rate:.4f} (prev={conflict_prev_rate:.4f}, init={conflict_init_rate:.4f}).\n')

    print('Done. Outputs in results/task1/, figures/task1/, model_report.md')


if __name__ == '__main__':
    main()
