function plot_section5_all_v2(dataDir)
% Section 5 plots (white background) + export .tikz
% Outputs:
%   figs_task2/Fig5A_fan_alignment_boxplot.tikz
%   figs_task2/Fig5B_fan_alignment_scatter.tikz
%   figs_task2/Fig5C_conflict_rate_by_season.tikz
%
% Requires:
%   task2_bias_analysis.csv
%   task2_season_summary.csv
% and matlab2tikz on path.

    if nargin < 1 || isempty(dataDir)
        dataDir = pwd;
    end

    biasFile   = find_file(dataDir, "task2_bias_analysis.csv");
    seasonFile = find_file(dataDir, "task2_season_summary.csv");

    Tw = readtable(biasFile,   "TextType","string");
    Ts = readtable(seasonFile, "TextType","string");

    % ---- Robust type conversions (key fix) ----
    Tw.conflict   = to01(Tw.conflict);         % 0/1 double
    Tw.corr_rank  = todouble(Tw.corr_rank);
    Tw.corr_pct   = todouble(Tw.corr_pct);

    Ts.season        = todouble(Ts.season);
    Ts.conflict_rate = todouble(Ts.conflict_rate);

    % Drop NaNs safely
    Tw = Tw(~isnan(Tw.corr_rank) & ~isnan(Tw.corr_pct), :);
    Ts = Ts(~isnan(Ts.season) & ~isnan(Ts.conflict_rate), :);

    rhoR = Tw.corr_rank;
    rhoP = Tw.corr_pct;

    overallCR = mean(Tw.conflict, "omitnan") * 100;  % now safe

    outDir = fullfile(dataDir, "figs_task2");
    if ~exist(outDir,"dir"), mkdir(outDir); end

    % Make sure matlab2tikz is available
    if exist("matlab2tikz","file") ~= 2
        error("matlab2tikz not found. Please add it to MATLAB path: addpath(genpath('matlab2tikz'))");
    end

    % ========= FIG 5A: Boxplot (white background) =========
    figA = figure("Color","w"); ax = axes(figA); hold(ax,"on"); box(ax,"on"); grid(ax,"on");
    set(ax,"Color","w","XColor","k","YColor","k","GridColor",[.85 .85 .85],"FontSize",10);

    group = [repmat("Rank", numel(rhoR), 1); repmat("Percent", numel(rhoP), 1)];
    y = [rhoR; rhoP];

    boxplot(ax, y, group, "Symbol",".");  % simple and matlab2tikz-friendly
    ylim(ax,[0 1]);
    ylabel(ax,"\rho_{fan} (Spearman)");
    title(ax, sprintf("Weekly Fan-Alignment (N=%d weeks)", height(Tw)));

    muR = mean(rhoR,"omitnan"); muP = mean(rhoP,"omitnan");
    text(ax, 1, min(0.98, muR+0.07), sprintf("mean=%.3f", muR), ...
        "FontWeight","bold","HorizontalAlignment","center");
    text(ax, 2, min(0.98, muP+0.07), sprintf("mean=%.3f", muP), ...
        "FontWeight","bold","HorizontalAlignment","center");

    tikzA = fullfile(outDir,"Fig5A_fan_alignment_boxplot.tikz");
    matlab2tikz(tikzA, "showInfo", false);
    close(figA);

    % ========= FIG 5B: Scatter (Percent vs Rank) =========
    figB = figure("Color","w"); ax = axes(figB); hold(ax,"on"); box(ax,"on"); grid(ax,"on");
    set(ax,"Color","w","XColor","k","YColor","k","GridColor",[.85 .85 .85],"FontSize",10);

    scatter(ax, rhoR, rhoP, 14, "filled");
    plot(ax, [0 1], [0 1], "--", "LineWidth", 1.1); % diagonal
    xlim(ax,[0 1]); ylim(ax,[0 1]);
    xlabel(ax,"Rank Method: \rho_{fan}");
    ylabel(ax,"Percent Method: \rho_{fan}");
    title(ax,"Fan-Alignment: Percent vs Rank");

    pctBetter = mean(rhoP > rhoR, "omitnan") * 100;
    text(ax, 0.03, 0.95, sprintf("Percent > Rank in %.1f%% of weeks", pctBetter), ...
        "Units","normalized","FontWeight","bold");

    tikzB = fullfile(outDir,"Fig5B_fan_alignment_scatter.tikz");
    matlab2tikz(tikzB, "showInfo", false);
    close(figB);

    % ========= FIG 5C: Conflict rate by season =========
    figC = figure("Color","w"); ax = axes(figC); hold(ax,"on"); box(ax,"on"); grid(ax,"on");
    set(ax,"Color","w","XColor","k","YColor","k","GridColor",[.85 .85 .85],"FontSize",10);

    season = Ts.season;
    cr = Ts.conflict_rate * 100;

    bar(ax, season, cr);
    yline(ax, overallCR, "-", sprintf("overall %.1f%%", overallCR), "LineWidth", 1.2);
    xlabel(ax,"Season");
    ylabel(ax,"Conflict rate (%)");
    title(ax,"Rank vs Percent Disagreement by Season");

    % label top-3 seasons
    [~, idx] = maxk(cr, min(3,numel(cr)));
    for k = 1:numel(idx)
        text(ax, season(idx(k)), cr(idx(k)) + 1.5, sprintf("S%d", season(idx(k))), ...
            "HorizontalAlignment","center","FontWeight","bold");
    end

    tikzC = fullfile(outDir,"Fig5C_conflict_rate_by_season.tikz");
    matlab2tikz(tikzC, "showInfo", false);
    close(figC);

    fprintf("Saved tikz to:\n  %s\n  %s\n  %s\n", tikzA, tikzB, tikzC);
end

% ---------------- helpers ----------------
function fp = find_file(dataDir, fname)
    cand = fullfile(dataDir, fname);
    if isfile(cand), fp = cand; return; end
    cand = fullfile(pwd, fname);
    if isfile(cand), fp = cand; return; end
    error("Cannot find %s. Put it in %s or current folder.", fname, dataDir);
end

function x = todouble(v)
    if isnumeric(v), x = double(v); return; end
    if islogical(v), x = double(v); return; end
    if iscategorical(v), v = string(v); end
    if iscell(v), v = string(v); end
    if isstring(v) || ischar(v)
        x = str2double(string(v));
        return;
    end
    error("Unsupported type: %s", class(v));
end

function x = to01(v)
    if islogical(v), x = double(v); return; end
    if isnumeric(v), x = double(v); return; end
    if iscategorical(v), v = string(v); end
    if iscell(v), v = string(v); end
    if isstring(v) || ischar(v)
        v = lower(strtrim(string(v)));
        truthy = (v=="1" | v=="true" | v=="t" | v=="yes" | v=="y");
        falsy  = (v=="0" | v=="false"| v=="f" | v=="no"  | v=="n");
        x = nan(size(v));
        x(truthy)=1; x(falsy)=0;
        idx = isnan(x);
        x(idx) = str2double(v(idx));
        x = double(x);
        return;
    end
    error("Unsupported type for to01: %s", class(v));
end
