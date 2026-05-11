function make_paper_figs()
%MAKE_PAPER_FIGS  Generate paper-ready figures from results/task1/*.csv
%
% Folder structure (yours):
%   scripts/   <- this file + paper_style.m
%   results/task1/   <- csv outputs
%   figures/task1/   <- saved figures
    ONLY_FIG1 = true;

    here = fileparts(mfilename('fullpath'));
    addpath(genpath(fullfile(here,'matlab2tikz')));
    RES  = fullfile(here, '..', 'results', 'task1');
    FIG  = fullfile(here, '..', 'figures', 'task1');
    if ~exist(FIG,'dir'); mkdir(FIG); end

    % ---------- Load CSV ----------
    Tfan  = readtable(fullfile(RES,'fan_vote_estimates.csv'));
    Tdg   = readtable(fullfile(RES,'delta_grid.csv'));
    TsW   = readtable(fullfile(RES,'sensitivity_W.csv'));
    TsT   = readtable(fullfile(RES,'sensitivity_TEMP_K.csv'));
    TlooW = readtable(fullfile(RES,'loo_W.csv'));
    TlooT = readtable(fullfile(RES,'loo_TEMP_K.csv'));

    % ---------- Colors (green theme) ----------
    cScatter = [0.55 0.80 0.55];   % light green
    cLine    = [0.10 0.45 0.18];   % deep green
    cLine2   = [0.05 0.30 0.12];   % darker green

    %% ============================================================
    %  Fig 1: Fan vs Judge (percent & rank)
    %  - bigger points, not too pale
    %  - smooth/bin line in deep green
    %  - flatter aspect ratio
    % =============================================================
    fig = figure('Name','Fig_FanVsJudge','Color','w');
    set(fig,'ToolBar','none','MenuBar','none');
    set(fig,'Units','inches','Position',[1 1 6.6 2.7]);  % smaller to fit page
    tlo = tiledlayout(fig,1,2,'TileSpacing','compact','Padding','compact');

    methods = unique(string(Tfan.method));
    % keep order if possible
    prefer = ["percent","rank"];
    methods = [prefer(ismember(prefer,methods)), methods(~ismember(methods,prefer))];

    for k = 1:min(2,numel(methods))
        m = methods(k);
        Tk = Tfan(string(Tfan.method)==m, :);

        x = Tk.judge_signal;
        y = Tk.p_B_rel;   % <-- your relative fan share column

        % drop NaN
        ok = isfinite(x) & isfinite(y);
        x = x(ok); y = y(ok);

        ax = nexttile(tlo,k);
        try
            ax.Toolbar.Visible = 'off';
        catch
        end

        % scatter (bigger + greener + less transparent)
        s = scatter(ax, x, y, 9, 'filled', ...
            'MarkerFaceColor', cScatter, 'MarkerEdgeColor','none');
        % transparency (older MATLAB may not support -> try/catch)
        try
            s.MarkerFaceAlpha = 0.18;
            s.MarkerEdgeAlpha = 0.0;
        catch
        end

        hold(ax,'on');

        % binned mean line (deep green)
        [xc, ym] = binned_mean(x, y, 12);
        hline = plot(ax, xc, ym, '-', 'Color', cLine, 'LineWidth', 2.6);
        try
            uistack(hline, 'top');
        catch
        end

        paper_style(ax);

        xlabel(ax,'Judge Signal');
        ylabel(ax,'Relative Fan Share (p_B / mean(p_B))');
        ttl = title(ax, "Method: " + m, 'FontWeight','normal');
        try
            ttl.Color = [0 0 0];
        catch
        end
    end

    exportgraphics(fig, fullfile(FIG,'Fig_FanVsJudge.png'), ...
        'Resolution', 450, 'BackgroundColor','white');
    exportgraphics(fig, fullfile(FIG,'Fig_FanVsJudge.pdf'), ...
        'ContentType','vector', 'BackgroundColor','white');

    % matlab2tikz export (Figure 1) with compatibility fallback
    try
        try
            cleanfigure(fig);
        catch
            cleanfigure;
        end
        try
        matlab2tikz(fullfile(FIG,'Fig_FanVsJudge.tikz'), ...
            'figurehandle', fig, ...
            'standalone', false, ...
            'height', '2.7in', ...
            'width',  '6.6in');
        catch
            % fallback for older matlab2tikz versions
            matlab2tikz(fullfile(FIG,'Fig_FanVsJudge.tikz'));
        end
    catch ME
        warning('matlab2tikz export failed: %s', ME.message);
    end

    % post-process tikz to force black titles (safety)
    try
        tikz_path = fullfile(FIG,'Fig_FanVsJudge.tikz');
        if exist(tikz_path,'file')
            txt = fileread(tikz_path);
            txt = strrep(txt, 'title={Method: percent},', ...
                'title={Method: percent},\n title style={text=black},');
            txt = strrep(txt, 'title={Method: rank},', ...
                'title={Method: rank},\n title style={text=black},');
            fid = fopen(tikz_path,'w');
            fwrite(fid, txt);
            fclose(fid);
        end
    catch
    end

    if ONLY_FIG1
        fprintf('Done. Figure 1 saved to: %s\n', FIG);
        return;
    end

    %% ============================================================
    %  Fig 10: Delta trade-off (multi-metric + bottom summary table)
    %  - TOP: width (left y) + satisfaction/conflict (right y)
    %  - BOTTOM: text table (no more blank tile)
    % =============================================================
    fig = figure('Name','Fig_DeltaTradeoff','Color','w');
    set(fig,'Units','inches','Position',[1 1 7.8 4.2]); % not too tall
    tlo = tiledlayout(fig,2,1,'TileSpacing','compact','Padding','compact');

    % ---- Top plot ----
    ax1 = nexttile(tlo,1);
    x = Tdg.delta_smooth;

    yyaxis(ax1,'left');
    plot(ax1, x, Tdg.avg_width, '-o', 'LineWidth', 2.0, 'Color', cLine, ...
        'MarkerFaceColor', cLine);
    ylabel(ax1,'Avg interval width');

    yyaxis(ax1,'right');
    plot(ax1, x, Tdg.constraint_satisfaction, '-s', 'LineWidth', 2.0, 'Color', cLine2, ...
        'MarkerFaceColor', cLine2);
    hold(ax1,'on');
    plot(ax1, x, Tdg.smooth_conflict_rate, '--^', 'LineWidth', 1.6, 'Color', 'k', ...
        'MarkerFaceColor','k');
    ylabel(ax1,'Rate (satisfaction / conflict)');

    xlabel(ax1,'\delta_{smooth}');
    title(ax1,'Delta trade-off: width vs satisfaction (with conflict)', 'FontWeight','normal');
    legend(ax1, {'avg\_width','constraint\_satisfaction','smooth\_conflict\_rate'}, ...
        'Location','southeast');
    legend boxoff
    paper_style(ax1);

    % ---- Bottom "table" (as text) ----
    ax2 = nexttile(tlo,2);
    axis(ax2,'off');

    % choose an "elbow": among high satisfaction, smallest width
    sat = Tdg.constraint_satisfaction;
    cand = sat >= max(sat) - 0.01; % within 1% of best
    idx = find(cand);
    [~,ii] = min(Tdg.avg_width(idx));
    bestRow = idx(ii);

    header = sprintf('%-10s %-10s %-10s %-10s %-10s %-10s', ...
        'deltaS','deltaStart','avgW','medW','satA','conf');
    lines = strings(height(Tdg),1);
    for i=1:height(Tdg)
        mark = " ";
        if i==bestRow; mark="*"; end
        lines(i) = sprintf('%s%9.4f %10.4f %10.4f %10.4f %10.3f %10.4f', ...
            mark, Tdg.delta_smooth(i), Tdg.delta_start(i), Tdg.avg_width(i), ...
            Tdg.median_width(i), Tdg.constraint_satisfaction(i), Tdg.smooth_conflict_rate(i));
    end
    note = sprintf('\n* recommended (near-elbow): delta_smooth=%.4f, delta_start=%.4f', ...
        Tdg.delta_smooth(bestRow), Tdg.delta_start(bestRow));

    txt = strjoin([string(header); lines; string(note)], newline);
    text(ax2, 0.01, 0.98, txt, 'Units','normalized', ...
        'VerticalAlignment','top', 'FontName','Courier New', 'FontSize', 9, ...
        'Interpreter','none');

    exportgraphics(fig, fullfile(FIG,'Fig_DeltaTradeoff.png'), ...
        'Resolution', 450, 'BackgroundColor','white');

    %% ============================================================
    %  Robustness: Combine W_JUDGE & TEMP_K into ONE plot
    %  - x axis is "W=..." then "T=..."
    %  - Full-data: green solid
    %  - LOO-week: black dashed (only where available)
    % =============================================================
    fig = figure('Name','Fig_Robustness_Combined','Color','w');
    set(fig,'Units','inches','Position',[1 1 8.6 3.4]);
    ax = axes(fig);

    xW = 1:height(TsW);
    xT = (height(TsW)+2) + (1:height(TsT));
    sep = height(TsW) + 1;

    yFull = [TsW.consistency_B; nan; TsT.consistency_B];

    % map LOO onto the same x positions (NaN where missing)
    ylooW = nan(size(xW));
    [lia,loc] = ismember(TsW.W_JUDGE, TlooW.W_JUDGE);
    ylooW(lia) = TlooW.loo_consistency_B(loc(lia));

    ylooT = nan(size(xT));
    [lia2,loc2] = ismember(TsT.TEMP_K, TlooT.TEMP_K);
    ylooT(lia2) = TlooT.loo_consistency_B(loc2(lia2));

    yLOO = [ylooW(:); nan; ylooT(:)];

    xAll = [xW, sep, xT];

    hold(ax,'on');
    plot(ax, xAll, yFull, '-o', 'Color', cLine, 'LineWidth', 2.2, ...
        'MarkerFaceColor', cLine, 'DisplayName','Full-data');
    plot(ax, xAll, yLOO,  '--s', 'Color', 'k', 'LineWidth', 1.8, ...
        'MarkerFaceColor','w', 'DisplayName','LOO-week');

    % separator
    plot(ax, [sep sep], [0 1.05], '--', 'Color','k', 'LineWidth', 1.0, ...
        'HandleVisibility','off');

    % tick labels
    labels = strings(1, numel(xAll));
    for i=1:numel(xW)
        labels(i) = sprintf('W=%.2f', TsW.W_JUDGE(i));
    end
    labels(numel(xW)+1) = "|";
    for i=1:numel(xT)
        labels(numel(xW)+1+i) = sprintf('T=%g', TsT.TEMP_K(i));
    end

    ax.XTick = xAll;
    ax.XTickLabel = labels;
    ax.XTickLabelRotation = 45;

    ylim(ax, [0.4 1.02]);
    ylabel(ax,'Consistency / Robustness');
    title(ax,'Robustness profile (W\_JUDGE + TEMP\_K, full vs LOO)', 'FontWeight','normal');
    legend(ax,'Location','southeast'); legend boxoff
    paper_style(ax);

    exportgraphics(fig, fullfile(FIG,'Fig_Robustness_Combined.png'), ...
        'Resolution', 450, 'BackgroundColor','white');

    fprintf('Done. Figures saved to: %s\n', FIG);
end

% ---------- helper: binned mean ----------
function [xc, ym] = binned_mean(x, y, nbin)
    edges = linspace(min(x), max(x), nbin+1);
    xc = 0.5*(edges(1:end-1)+edges(2:end));
    ym = nan(size(xc));
    for i=1:nbin
        mask = (x>=edges(i) & x<edges(i+1));
        if i==nbin
            mask = (x>=edges(i) & x<=edges(i+1));
        end
        if any(mask)
            ym(i) = mean(y(mask), 'omitnan');
        end
    end
    ok = isfinite(ym);
    xc = xc(ok); ym = ym(ok);
end
