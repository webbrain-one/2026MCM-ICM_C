% Fig_pro_alignment_scatter_matlab.m
% Enhanced scatter of pro random effects with bubbles + inset

BASE = fullfile(fileparts(mfilename('fullpath')), '..', '..');
RESULTS = fullfile(BASE, 'results', 'task4');
OUT = fullfile(BASE, 'figures', 'task4');
if ~exist(OUT, 'dir'); mkdir(OUT); end

export_tikz = false; % set true after review
annotate_outlier = true;

set(groot,'defaultTextInterpreter','latex');
set(groot,'defaultAxesTickLabelInterpreter','latex');
set(groot,'defaultLegendInterpreter','latex');

pro_eff = readtable(fullfile(RESULTS, 'modelA_pro_effects.csv'));

x = pro_eff.re_J;
y = pro_eff.re_F;
n = pro_eff.n_pro;
sizes = sqrt(max(n,1));

% Percentile-based limits for dense cloud
xlim_main = prctile(x, [1 99]);
ylim_main = prctile(y, [1 99]);

colJ = [44,127,184]/255;
gray = [0.6,0.6,0.6];

fig = figure('Position',[100 100 640 520]);
ax = axes('Position',[0.12 0.12 0.68 0.76]);
hold(ax,'on');

scatter(ax, x, y, 30 + 6*sizes, colJ, 'filled', ...
    'MarkerFaceAlpha', 0.75, 'MarkerEdgeColor', 'w', 'MarkerEdgeAlpha', 0.8);

xline(ax, 0, '--', 'Color', gray, 'LineWidth', 0.8);
yline(ax, 0, '--', 'Color', gray, 'LineWidth', 0.8);

% Regression line
p = polyfit(x, y, 1);
xx = linspace(xlim_main(1), xlim_main(2), 100);
yy = polyval(p, xx);
plot(ax, xx, yy, '-', 'Color', [0.3 0.3 0.3], 'LineWidth', 1.0, 'HandleVisibility','off');

% Pearson correlation
r = corr(x, y, 'Rows','complete');
text(ax, xlim_main(1) + 0.03*range(xlim_main), ylim_main(2) - 0.05*range(ylim_main), ...
    sprintf('r = %.2f', r), 'FontSize', 10);

% Quadrant counts
Q1 = sum(x >= 0 & y >= 0);
Q2 = sum(x < 0 & y >= 0);
Q3 = sum(x < 0 & y < 0);
Q4 = sum(x >= 0 & y < 0);
text(ax, xlim_main(2) - 0.02*range(xlim_main), ylim_main(2) - 0.12*range(ylim_main), sprintf('Q1: %d', Q1), ...
    'HorizontalAlignment','right', 'FontSize', 8);
text(ax, xlim_main(1) + 0.02*range(xlim_main), ylim_main(2) - 0.12*range(ylim_main), sprintf('Q2: %d', Q2), ...
    'HorizontalAlignment','left', 'FontSize', 8);
text(ax, xlim_main(1) + 0.02*range(xlim_main), ylim_main(1) + 0.08*range(ylim_main), sprintf('Q3: %d', Q3), ...
    'HorizontalAlignment','left', 'FontSize', 8);
text(ax, xlim_main(2) - 0.02*range(xlim_main), ylim_main(1) + 0.08*range(ylim_main), sprintf('Q4: %d', Q4), ...
    'HorizontalAlignment','right', 'FontSize', 8);

% Bubble-size legend
hold(ax,'on');
h1 = scatter(ax, nan, nan, 30 + 6*sqrt(20), colJ, 'filled');
h2 = scatter(ax, nan, nan, 30 + 6*sqrt(50), colJ, 'filled');
h3 = scatter(ax, nan, nan, 30 + 6*sqrt(120), colJ, 'filled');
legend(ax, [h1 h2 h3], {'n_{pro}=20','n_{pro}=50','n_{pro}=120'}, ...
    'Location','northeastoutside');

% Main axes styling
set(ax,'FontName','Times New Roman');
grid(ax,'on'); box(ax,'off');
ax.GridAlpha = 0.2;
xlabel(ax,'Pro effect (Judges)','FontName','Times New Roman');
ylabel(ax,'Pro effect (Fans)','FontName','Times New Roman');
title(ax,'Alignment of Pro Effects: Judges vs Fans (bubble size = n_{pro})','FontName','Times New Roman');
xlim(ax, xlim_main);
ylim(ax, ylim_main);

% Inset: full range
ax_in = axes('Position',[0.72 0.68 0.22 0.22]);
scatter(ax_in, x, y, 12, colJ, 'filled', 'MarkerFaceAlpha', 0.6, 'MarkerEdgeColor','none');
grid(ax_in,'on'); box(ax_in,'off');
ax_in.GridAlpha = 0.2;
xline(ax_in, 0, '--', 'Color', gray, 'LineWidth', 0.6);
yline(ax_in, 0, '--', 'Color', gray, 'LineWidth', 0.6);
set(ax_in,'FontSize',7);

% Optional outlier annotation
if annotate_outlier
    [~, idx] = max(abs(x) + abs(y));
    % Arrow in main axes pointing to boundary where outlier lies
    ox = min(max(x(idx), xlim_main(1)), xlim_main(2));
    oy = min(max(y(idx), ylim_main(1)), ylim_main(2));
    plot(ax, ox, oy, 'ko', 'MarkerSize', 3, 'HandleVisibility','off');
end

exportgraphics(fig, fullfile(OUT,'Fig_pro_alignment_scatter.pdf'));

if export_tikz
    matlab2tikz(fullfile(OUT,'Fig_pro_alignment_scatter.tikz'), ...
        'width','\\figurewidth','height','\\figureheight');
end

close(fig);
