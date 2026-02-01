function make_task2_figs()
%MAKE_TASK2_FIGS  Generate Task2 figures (MATLAB + tikz) for the paper.
%
% Outputs (figures/task2):
%   FigT2_corr_by_season.*
%   FigT2_corr_diff_by_season.*
%   FigT2_conflict_rate_by_season.*
%   FigT2_bias_direction_counts.*
%   FigT2_fan_gap_hist.*
%   FigT2_fan_gap_box.*
%   FigT2_conflict_heatmap.*
%   FigT2_corr_scatter.*
%   FigT2_nactive_vs_conflict.*
%   FigT2_weekly_conflict_rate.*
%   FigT2_corr_diff_hist.*
%   FigT2_controversial_bars.*
%   FigT2_counterfactual_rates.*

    here = fileparts(mfilename('fullpath'));
    RES  = fullfile(here, '..', 'results');
    FIG  = fullfile(here, '..', 'figures', 'task2');
    if ~exist(FIG,'dir'); mkdir(FIG); end

    % optional matlab2tikz
    mtz = fullfile(here, 'matlab2tikz');
    if exist(mtz, 'dir')
        addpath(genpath(mtz));
    end

    % theme colors (match existing green/blue style)
    cBlue  = [0.20 0.45 0.70];
    cGreen = [0.52 0.78 0.68];
    cDeepG = [0.10 0.45 0.18];
    cGray  = [0.55 0.55 0.55];

    % ---------- Load data ----------
    T = readtable(fullfile(RES,'task2_bias_analysis.csv'));
    Tc = readtable(fullfile(RES,'task2_counterfactual_results.csv'));
    Tsum = readtable(fullfile(RES,'task2_controversial_summary.csv'));

    % Guard: ensure logicals (robust to string/cell/categorical)
    T.conflict = toLogical(T.conflict);
    Tc.rank_elim = toLogical(Tc.rank_elim);
    Tc.pct_elim = toLogical(Tc.pct_elim);
    Tc.save_elim = toLogical(Tc.save_elim);
    Tc.pct_bottom2 = toLogical(Tc.pct_bottom2);

    %% ============================================================
    % 1) Avg correlations by season (rank vs percent)
    % =============================================================
    Gs = groupsummary(T,'season','mean',{'corr_rank','corr_pct','corr_diff','conflict','n_active'});
    fig = base_fig(6.2,3.0);
    ax = gca; hold(ax,'on');
    plot(ax, Gs.season, Gs.mean_corr_rank, '-o', 'Color', cBlue, 'LineWidth', 1.8, ...
        'MarkerFaceColor', cBlue, 'MarkerSize', 4.5);
    plot(ax, Gs.season, Gs.mean_corr_pct, '-s', 'Color', cGreen, 'LineWidth', 1.8, ...
        'MarkerFaceColor', cGreen, 'MarkerSize', 4.5);
    paper_style(ax);
    xlabel(ax,'Season');
    ylabel(ax,'Spearman with Fan Votes');
    title(ax,'Fan Influence by Season', 'FontWeight','normal');
    legend(ax, {'Rank method','Percent method'}, 'Location','northwest', 'Box','off');
    save_all(gcf, FIG, 'FigT2_corr_by_season', 6.2, 3.0);

    %% ============================================================
    % 2) Corr diff by season
    % =============================================================
    fig = base_fig(6.2,3.0);
    ax = gca; hold(ax,'on');
    plot(ax, Gs.season, Gs.mean_corr_diff, '-o', 'Color', cDeepG, 'LineWidth', 1.8, ...
        'MarkerFaceColor', cGreen, 'MarkerSize', 4.5);
    yline(ax, 0, '--', 'Color', cGray, 'LineWidth', 1.0);
    paper_style(ax);
    xlabel(ax,'Season');
    ylabel(ax,'Corr Diff (Percent - Rank)');
    title(ax,'Fan Bias Gap by Season', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_corr_diff_by_season', 6.2, 3.0);

    %% ============================================================
    % 3) Conflict rate by season
    % =============================================================
    fig = base_fig(6.2,3.0);
    ax = gca; hold(ax,'on');
    plot(ax, Gs.season, Gs.mean_conflict, '-o', 'Color', cBlue, 'LineWidth', 1.8, ...
        'MarkerFaceColor', cBlue, 'MarkerSize', 4.5);
    paper_style(ax);
    xlabel(ax,'Season');
    ylabel(ax,'Conflict Rate');
    title(ax,'Rank vs Percent: Conflict Rate by Season', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_conflict_rate_by_season', 6.2, 3.0);

    %% ============================================================
    % 4) Bias direction counts
    % =============================================================
    fig = base_fig(4.8,3.2);
    ax = gca;
    cats = categorical(string(T.bias_direction));
    desired = {'Percent_Favors_Fans','Rank_Favors_Fans','Tie','None'};
    existing = categories(cats);
    order = desired(ismember(desired, existing));
    if ~isempty(order)
        cats = reordercats(cats, order);
    end
    counts = countcats(cats);
    b = bar(ax, counts, 'FaceColor', cGreen, 'EdgeColor', 'none');
    paper_style(ax);
    ax.XTickLabel = categories(cats);
    ax.XTickLabelRotation = 20;
    ylabel(ax,'Count');
    title(ax,'Bias Direction Counts', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_bias_direction_counts', 4.8, 3.2);

    %% ============================================================
    % 5) Fan gap histogram (conflict weeks)
    % =============================================================
    fig = base_fig(5.2,3.2);
    ax = gca;
    gap = T.fan_vote_gap(T.conflict);
    histogram(ax, gap, 18, 'FaceColor', cGreen, 'EdgeColor','none');
    paper_style(ax);
    xlabel(ax,'Fan Vote Gap (rank victim - pct victim)');
    ylabel(ax,'Count');
    title(ax,'Fan Vote Gap in Conflict Weeks', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_fan_gap_hist', 5.2, 3.2);

    %% ============================================================
    % 6) Fan gap boxplot by bias direction
    % =============================================================
    fig = base_fig(5.2,3.2);
    ax = gca;
    ok = T.conflict & isfinite(T.fan_vote_gap);
    boxplot(ax, T.fan_vote_gap(ok), T.bias_direction(ok), 'Symbol','');
    paper_style(ax);
    ylabel(ax,'Fan Vote Gap');
    title(ax,'Fan Vote Gap by Bias Direction', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_fan_gap_box', 5.2, 3.2);

    %% ============================================================
    % 7) Conflict heatmap (season x week)
    % =============================================================
    fig = base_fig(6.2,3.8);
    ax = gca;
    seasons = unique(T.season);
    weeks = unique(T.week);
    M = nan(numel(seasons), numel(weeks));
    for i = 1:numel(seasons)
        for j = 1:numel(weeks)
            sel = T.season == seasons(i) & T.week == weeks(j);
            if any(sel)
                M(i,j) = mean(T.conflict(sel));
            end
        end
    end
    imagesc(ax, weeks, seasons, M);
    colormap(ax, [1 1 1; cGreen; cBlue]);
    c = colorbar(ax); c.Label.String = 'Conflict';
    paper_style(ax);
    xlabel(ax,'Week'); ylabel(ax,'Season');
    title(ax,'Conflict Heatmap (Season x Week)', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_conflict_heatmap', 6.2, 3.8);

    %% ============================================================
    % 8) Corr scatter (rank vs percent)
    % =============================================================
    fig = base_fig(4.6,4.0);
    ax = gca; hold(ax,'on');
    scatter(ax, T.corr_rank, T.corr_pct, 16, cGreen, 'filled', ...
        'MarkerFaceAlpha', 0.35, 'MarkerEdgeColor','none');
    xlim(ax, [0 1]); ylim(ax, [0 1]);
    plot(ax, [0 1], [0 1], '--', 'Color', cGray, 'LineWidth', 1.0);
    paper_style(ax);
    xlabel(ax,'Spearman (Rank)');
    ylabel(ax,'Spearman (Percent)');
    title(ax,'Fan Influence: Rank vs Percent', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_corr_scatter', 4.6, 4.0);

    %% ============================================================
    % 9) N active vs conflict (scatter + smooth)
    % =============================================================
    fig = base_fig(5.2,3.2);
    ax = gca; hold(ax,'on');
    scatter(ax, T.n_active, double(T.conflict), 18, cBlue, 'filled', ...
        'MarkerFaceAlpha', 0.35, 'MarkerEdgeColor','none');
    [xc, ym] = binned_mean(T.n_active, double(T.conflict), 8);
    plot(ax, xc, ym, '-', 'Color', cDeepG, 'LineWidth', 2.0);
    paper_style(ax);
    xlabel(ax,'Active Contestants');
    ylabel(ax,'Conflict Probability');
    title(ax,'Conflict vs Field Size', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_nactive_vs_conflict', 5.2, 3.2);

    %% ============================================================
    % 10) Weekly conflict rate across seasons
    % =============================================================
    Gw = groupsummary(T,'week','mean',{'conflict','corr_diff'});
    fig = base_fig(5.6,3.2);
    ax = gca; hold(ax,'on');
    plot(ax, Gw.week, Gw.mean_conflict, '-o', 'Color', cGreen, 'LineWidth', 1.8, ...
        'MarkerFaceColor', cGreen, 'MarkerSize', 4.5);
    paper_style(ax);
    xlabel(ax,'Week');
    ylabel(ax,'Conflict Rate');
    title(ax,'Conflict Rate by Week', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_weekly_conflict_rate', 5.6, 3.2);

    %% ============================================================
    % 11) Corr diff distribution
    % =============================================================
    fig = base_fig(5.2,3.2);
    ax = gca;
    histogram(ax, T.corr_diff, 20, 'FaceColor', cBlue, 'EdgeColor','none');
    paper_style(ax);
    xlabel(ax,'Corr Diff (Percent - Rank)');
    ylabel(ax,'Count');
    title(ax,'Distribution of Fan Bias Gap', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_corr_diff_hist', 5.2, 3.2);

    %% ============================================================
    % 12) Controversial contestants (bar chart)
    % =============================================================
    if ~isempty(Tsum)
        fig = base_fig(6.2,3.2);
        ax = gca;
        cats = categorical(Tsum.celebrity_name);
        Y = [Tsum.rank_elim_weeks, Tsum.pct_elim_weeks, Tsum.save_elim_weeks];
        bar(ax, cats, Y, 'grouped');
        paper_style(ax);
        xlabel(ax,'Contestant');
        ylabel(ax,'Weeks Eliminated');
        title(ax,'Controversial Contestants: Counterfactual Outcomes', 'FontWeight','normal');
        legend(ax, {'Rank','Percent','Judge Save'}, 'Location','northwest', 'Box','off');
        save_all(gcf, FIG, 'FigT2_controversial_bars', 6.2, 3.2);
    end

    %% ============================================================
    % 13) Counterfactual rates (overall)
    % =============================================================
    fig = base_fig(4.8,3.2);
    ax = gca;
    rates = [mean(Tc.rank_elim), mean(Tc.pct_elim), mean(Tc.save_elim)];
    b = bar(ax, rates, 'FaceColor', cGreen, 'EdgeColor','none');
    paper_style(ax);
    ax.XTickLabel = {'Rank','Percent','Judge Save'};
    ylabel(ax,'Elimination Rate');
    title(ax,'Overall Elimination Rates', 'FontWeight','normal');
    save_all(gcf, FIG, 'FigT2_counterfactual_rates', 4.8, 3.2);
end

% ---- helpers ----
function fig = base_fig(w, h)
    fig = figure('Color','w');
    set(fig,'ToolBar','none','MenuBar','none');
    set(fig,'Units','inches','Position',[1 1 w h]);
end

function save_all(fig, figdir, name, w, h)
    if nargin < 5
        w = 6.0; h = 3.5;
    end
    set(fig, 'Units','inches','Position',[1 1 w h]);
    exportgraphics(fig, fullfile(figdir, [name '.png']), ...
        'Resolution', 450, 'BackgroundColor','white');
    exportgraphics(fig, fullfile(figdir, [name '.pdf']), ...
        'ContentType','vector', 'BackgroundColor','white');
    if exist('matlab2tikz','file') == 2
        try
            try
                cleanfigure(fig);
            catch
                cleanfigure;
            end
            try
                matlab2tikz(fullfile(figdir, [name '.tikz']), ...
                    'figurehandle', fig, ...
                    'standalone', false, ...
                    'height', sprintf('%.2fin', h), ...
                    'width',  sprintf('%.2fin', w));
            catch
                matlab2tikz(fullfile(figdir, [name '.tikz']));
            end
        catch ME
            warning('matlab2tikz export failed: %s', ME.message);
        end
    end
    close(fig);
end

function [xc, ym] = binned_mean(x, y, nbins)
    x = x(:); y = y(:);
    ok = isfinite(x) & isfinite(y);
    x = x(ok); y = y(ok);
    edges = linspace(min(x), max(x), nbins+1);
    xc = zeros(nbins,1);
    ym = zeros(nbins,1);
    for i = 1:nbins
        sel = x >= edges(i) & x < edges(i+1);
        if i == nbins
            sel = x >= edges(i) & x <= edges(i+1);
        end
        xc(i) = mean(edges(i:i+1));
        if any(sel)
            ym(i) = mean(y(sel));
        else
            ym(i) = NaN;
        end
    end
    % drop NaNs
    keep = isfinite(ym);
    xc = xc(keep); ym = ym(keep);
end

function L = toLogical(x)
    % Robust conversion to logical for numeric / logical / string / cell / categorical
    if islogical(x)
        L = x;
        return;
    end
    if isnumeric(x)
        L = x ~= 0;
        return;
    end
    if iscategorical(x)
        x = string(x);
    end
    if isstring(x)
        s = lower(strtrim(x));
        L = ismember(s, ["1","true","t","yes","y"]);
        return;
    end
    if iscell(x)
        try
            s = lower(strtrim(string(x)));
            L = ismember(s, ["1","true","t","yes","y"]);
        catch
            % fallback: treat non-empty as true
            L = ~cellfun(@isempty, x);
        end
        return;
    end
    % fallback
    try
        L = logical(x);
    catch
        L = false(size(x));
    end
end
