function make_task4_figs()
%MAKE_TASK4_FIGS  Generate Task4 figures in MATLAB style + tikz export.
%
% Outputs (figures/task4):
%   FigT4_tradeoff.(png/pdf/tikz)
%   FigT4_season_metrics.(png/pdf/tikz)
%   FigT4_balance_fii.(png/pdf/tikz)

    here = fileparts(mfilename('fullpath'));
    RES  = fullfile(here, '..', 'results');
    FIG  = fullfile(here, '..', 'figures', 'task4');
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

    % ---------- Load data ----------
    Tgrid   = readtable(fullfile(RES, 'task4_param_grid_train.csv'));
    Tweek   = readtable(fullfile(RES, 'task4_weekly_results.csv'));
    pathFII = fullfile(RES, 'task4_fii_by_week_test.csv');
    hasFII  = exist(pathFII, 'file') == 2;
    if hasFII
        Tfii = readtable(pathFII);
    end

    % best params (optional)
    best = struct('alpha', nan, 'beta', nan, 'p', nan);
    pathBest = fullfile(RES, 'task4_best_params.json');
    if exist(pathBest, 'file') == 2
        best = jsondecode(fileread(pathBest));
    end

    %% ============================================================
    % FigT4_tradeoff: RescueRate vs DeltaRho (color = ChangeRate)
    % =============================================================
    fig = figure('Name','FigT4_tradeoff','Color','w');
    set(fig,'ToolBar','none','MenuBar','none');
    set(fig,'Units','inches','Position',[1 1 4.6 3.6]);
    ax = axes(fig);
    hold(ax,'on');

    % green gradient colormap
    cmap = [linspace(0.78,0.10,64)', linspace(0.90,0.45,64)', linspace(0.80,0.18,64)'];
    scatter(ax, Tgrid.delta_rho_mean, Tgrid.rescue_rate, 60, Tgrid.change_rate, ...
        'filled', 'MarkerEdgeColor',[0 0 0], 'LineWidth',0.3);
    colormap(ax, cmap);
    cb = colorbar(ax);
    cb.Label.String = 'Change Rate';

    % mark best params
    if ~isnan(best.alpha)
        idx = abs(Tgrid.alpha - best.alpha) < 1e-8 & ...
              abs(Tgrid.beta  - best.beta ) < 1e-8 & ...
              abs(Tgrid.p     - best.p    ) < 1e-8;
        if any(idx)
            plot(ax, Tgrid.delta_rho_mean(idx), Tgrid.rescue_rate(idx), '*', ...
                'MarkerSize', 12, 'Color', cDeepG, 'LineWidth', 1.2);
        end
    end

    paper_style(ax);
    xlabel(ax, 'Balance Gap \Delta\rho (lower is better)');
    ylabel(ax, 'Rescue Rate (higher is better)');
    title(ax, 'Task4 Parameter Trade-off', 'FontWeight','normal');

    save_all(fig, FIG, 'FigT4_tradeoff', 4.6, 3.6);

    %% ============================================================
    % FigT4_season_metrics: ChangeRate + RescueRate by Season
    % =============================================================
    fig = figure('Name','FigT4_season_metrics','Color','w');
    set(fig,'ToolBar','none','MenuBar','none');
    set(fig,'Units','inches','Position',[1 1 6.6 3.2]);
    tlo = tiledlayout(fig,1,2,'TileSpacing','compact','Padding','compact');

    % season summaries
    G = groupsummary(Tweek, {'split','season'}, {'mean','sum'}, ...
        {'changed','injustice_count','rescued_count'});
    G.rescue_rate = G.sum_rescued_count ./ G.sum_injustice_count;

    ax1 = nexttile(tlo,1);
    hold(ax1,'on');
    plot_split(ax1, G, 'changed', cBlue, cGreen);
    paper_style(ax1);
    title(ax1, 'Change Rate by Season', 'FontWeight','normal');
    xlabel(ax1, 'Season');
    ylabel(ax1, 'Change Rate');
    legend(ax1, {'train','test'}, 'Location','best', 'Box','off');

    ax2 = nexttile(tlo,2);
    hold(ax2,'on');
    plot_split(ax2, G, 'rescue_rate', cBlue, cGreen);
    paper_style(ax2);
    title(ax2, 'Rescue Rate by Season', 'FontWeight','normal');
    xlabel(ax2, 'Season');
    ylabel(ax2, 'Rescue Rate');
    legend(ax2, {'train','test'}, 'Location','best', 'Box','off');

    save_all(fig, FIG, 'FigT4_season_metrics', 6.6, 3.2);

    %% ============================================================
    % FigT4_balance_fii: DeltaRho box + FII by week (test)
    % =============================================================
    fig = figure('Name','FigT4_balance_fii','Color','w');
    set(fig,'ToolBar','none','MenuBar','none');
    set(fig,'Units','inches','Position',[1 1 6.6 3.2]);
    tlo = tiledlayout(fig,1,2,'TileSpacing','compact','Padding','compact');

    ax1 = nexttile(tlo,1);
    boxplot(ax1, Tweek.delta_rho, Tweek.split, 'Symbol','');
    paper_style(ax1);
    title(ax1, 'Balance Gap \Delta\rho (week-level)', 'FontWeight','normal');
    ylabel(ax1, '\Delta\rho');

    ax2 = nexttile(tlo,2);
    if hasFII
        Gf = groupsummary(Tfii, 'week', 'mean', 'FII');
        plot(ax2, Gf.week, Gf.mean_FII, '-o', 'Color', cDeepG, ...
            'MarkerFaceColor', cGreen, 'LineWidth', 1.8, 'MarkerSize', 4.5);
        paper_style(ax2);
        title(ax2, 'Fan Impact Index by Week (test)', 'FontWeight','normal');
        xlabel(ax2, 'Week');
        ylabel(ax2, 'FII');
    else
        text(ax2, 0.5, 0.5, 'FII not available', 'HorizontalAlignment','center');
        axis(ax2, 'off');
    end

    save_all(fig, FIG, 'FigT4_balance_fii', 6.6, 3.2);
end

% ---- helper: save png/pdf + tikz if available ----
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

% ---- helper: plot train/test lines by season ----
function plot_split(ax, G, field, cTrain, cTest)
    splits = {'train','test'};
    colors = {cTrain, cTest};
    for k = 1:2
        s = splits{k};
        sub = G(strcmpi(G.split, s), :);
        if isempty(sub); continue; end
        x = sub.season;
        if strcmp(field, 'changed')
            y = sub.mean_changed;
        else
            y = sub.(field);
        end
        plot(ax, x, y, '-o', 'Color', colors{k}, ...
            'LineWidth', 1.8, 'MarkerFaceColor', colors{k}, 'MarkerSize', 4.5);
    end
end
