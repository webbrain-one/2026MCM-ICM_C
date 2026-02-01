% Fig12_variance_components_matlab.m
% Dot-and-whisker plot for random-effect variance components (no bars)

BASE = fullfile(fileparts(mfilename('fullpath')), '..', '..');
RESULTS = fullfile(BASE, 'results', 'task4');
OUT = fullfile(BASE, 'figures', 'task4');
if ~exist(OUT, 'dir'); mkdir(OUT); end

export_tikz = false; % set true after review

set(groot,'defaultTextInterpreter','latex');
set(groot,'defaultAxesTickLabelInterpreter','latex');
set(groot,'defaultLegendInterpreter','latex');

coeff = readtable(fullfile(RESULTS, 'modelA_coefficients.csv'));

df = coeff(ismember(coeff.term, {'pro_name Var','celebrity Var'}), :);
[~, order] = ismember({'pro_name Var','celebrity Var'}, df.term);
df = df(order,:);

labels = categorical({'Pro variance','Celebrity variance'});
x = 1:2;
dx = 0.12;

colJ = [44,127,184]/255;
colF = [127,205,187]/255;

fig = figure('Position',[100 100 600 380]);
hold on;

% Clamp lower CI at 0
ci_low_J = max(df.ci_low_J, 0);
ci_low_F = max(df.ci_low_F, 0);

% Judges
xJ = x - dx;
errJ = [df.coef_J - ci_low_J, df.ci_high_J - df.coef_J];
errorbar(xJ, df.coef_J, errJ(:,1), errJ(:,2), 'o', ...
    'Color', colJ, 'MarkerFaceColor', colJ, 'LineWidth', 1.2, 'CapSize', 6);

% Fans
xF = x + dx;
errF = [df.coef_F - ci_low_F, df.ci_high_F - df.coef_F];
errorbar(xF, df.coef_F, errF(:,1), errF(:,2), 's', ...
    'Color', colF, 'MarkerFaceColor', colF, 'LineWidth', 1.2, 'CapSize', 6);

set(gca,'XTick',x,'XTickLabel',labels,'FontName','Times New Roman');
ylabel('Variance component','FontName','Times New Roman');
title('Random-effect Variance Components (Pro vs Celebrity)','FontName','Times New Roman');
grid on; box off;
ax = gca;
ax.XGrid = 'off';
ax.YGrid = 'on';
ax.GridAlpha = 0.2;

legend({'Judges','Fans'}, 'Location','northeastoutside');

exportgraphics(fig, fullfile(OUT,'Fig12_variance_components.pdf'));

if export_tikz
    matlab2tikz(fullfile(OUT,'Fig12_variance_components.tikz'), ...
        'width','\\figurewidth','height','\\figureheight');
end

close(fig);
