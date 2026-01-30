import pandas as pd
import numpy as np
import re
import os
import time

# ================= 配置区域 =================
INPUT_FILE = '../data/cleaned_data.csv'         # 清洗后的数据路径
OUTPUT_FILE = '../results/simulation_ab_raw.csv' # 输出结果路径
N_SIMULATIONS = 20000  # 模拟次数 (建议 1w-5w)
# ===========================================

def get_elimination_week(result_str):
    """解析淘汰周，如果未淘汰返回 99"""
    if pd.isna(result_str): return 99
    result_str = str(result_str).strip()
    match = re.search(r'Eliminated Week (\d+)', result_str, re.IGNORECASE)
    if match:
        return int(match.group(1))
    if any(x in result_str.lower() for x in ['winner', 'place', 'runner']):
        return 99
    return 99

def prepare_data(file_path):
    """将清洗后的宽表转换为长表"""
    print(f"正在读取数据: {file_path}...")
    df = pd.read_csv(file_path)
    
    long_rows = []
    # 动态获取最大周数，或者硬编码 11
    max_weeks = 11 
    
    for _, row in df.iterrows():
        season = row['season']
        contestant = row['celebrity_name']
        elim_week = get_elimination_week(row['results'])
        
        for w in range(1, max_weeks + 1):
            scores = []
            for j in range(1, 5):
                col = f'week{w}_judge{j}_score'
                if col in df.columns and pd.notna(row[col]):
                    scores.append(row[col])
            
            if not scores: continue 
            
            status = 'Safe'
            if w == elim_week: status = 'Eliminated'
            elif w > elim_week: continue 
            
            long_rows.append({
                'Season': season,
                'Week': w,
                'Contestant': contestant,
                'Judge_Avg': np.mean(scores),
                'Status': status
            })
            
    return pd.DataFrame(long_rows)

def calculate_scores(season, judge_avgs, fan_shares):
    """核心规则引擎：根据赛季计算总分 (Pandas版，无需Scipy)"""
    use_rank_system = (season <= 2) or (season >= 28)
    
    if use_rank_system:
        # Rank 制：分数越高 -> 负值越小 -> 排名越前(1)
        # 使用 Pandas 的 rank 方法处理并列 (method='min')
        j_ranks = pd.Series(-judge_avgs).rank(method='min').values
        f_ranks = pd.Series(-fan_shares).rank(method='min').values
        
        total_score = j_ranks + f_ranks
        # Rank Sum 越大越危险
        return total_score, 'max'
    else:
        # Percent 制
        j_sum = np.sum(judge_avgs)
        j_pct = (judge_avgs / j_sum * 100) if j_sum > 0 else np.zeros_like(judge_avgs)
        f_pct = fan_shares * 100
        total_score = j_pct + f_pct
        # Percent Sum 越小越危险
        return total_score, 'min'

def run_simulation(df_long):
    results = []
    grouped = list(df_long.groupby(['Season', 'Week']))
    total_groups = len(grouped)
    
    print(f"开始执行 A+B 模拟，共 {total_groups} 个节点...")
    start_time = time.time()
    
    for idx, ((season, week), group) in enumerate(grouped):
        # 简易进度条
        if idx % 10 == 0:
            elapsed = time.time() - start_time
            print(f"进度: {idx}/{total_groups} | 耗时: {elapsed:.1f}s | 当前: Season {season} Week {week}")

        contestants = group['Contestant'].values
        judge_avgs = group['Judge_Avg'].values
        statuses = group['Status'].values
        
        elim_indices = np.where(statuses == 'Eliminated')[0]
        has_elimination = len(elim_indices) > 0
        real_elim_idx = elim_indices[0] if has_elimination else -1
        
        valid_votes = []
        n_contestants = len(contestants)
        
        # 批量生成 (Vectorized Prior Generation)
        prior_alphas = np.ones(n_contestants)
        batch_votes = np.random.dirichlet(prior_alphas, size=N_SIMULATIONS)
        
        for i in range(N_SIMULATIONS):
            fan_shares = batch_votes[i]
            scores, criteria = calculate_scores(season, judge_avgs, fan_shares)
            
            if has_elimination:
                if criteria == 'max':
                    pred_elim = np.where(scores == np.max(scores))[0]
                else:
                    pred_elim = np.where(scores == np.min(scores))[0]
                
                if real_elim_idx in pred_elim:
                    valid_votes.append(fan_shares)
            else:
                # 无淘汰周，保留前 1000 个作为样本
                if i < 1000:
                    valid_votes.append(fan_shares)
        
        # 统计结果
        if len(valid_votes) > 0:
            valid_votes = np.array(valid_votes)
            means = valid_votes.mean(axis=0)
            stds = valid_votes.std(axis=0)
            lower = np.percentile(valid_votes, 2.5, axis=0)
            upper = np.percentile(valid_votes, 97.5, axis=0)
            
            for k, name in enumerate(contestants):
                results.append({
                    'Season': season,
                    'Week': week,
                    'Contestant': name,
                    'Est_Vote_Share': means[k],
                    'Uncertainty_Std': stds[k],
                    'CI_Lower': lower[k],
                    'CI_Upper': upper[k],
                    'Sample_Count': len(valid_votes),
                    'Real_Status': statuses[k]
                })
        else:
            # 兜底：未找到解
            for k, name in enumerate(contestants):
                results.append({
                    'Season': season,
                    'Week': week,
                    'Contestant': name,
                    'Est_Vote_Share': 1.0/n_contestants,
                    'Uncertainty_Std': 0,
                    'CI_Lower': 0, 'CI_Upper': 0,
                    'Sample_Count': 0,
                    'Real_Status': statuses[k]
                })

    return pd.DataFrame(results)

if __name__ == "__main__":
    # 确保输出目录存在
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # 运行
    df_long = prepare_data(INPUT_FILE)
    result_df = run_simulation(df_long)
    
    # 保存
    result_df.to_csv(OUTPUT_FILE, index=False)
    print(f"\n模拟完成！结果已保存至: {OUTPUT_FILE}")