% Fig_FanVsJudge_dumbbell_matlab.m
% Dumbbell + CI plot for key fixed effects (standardized)

BASE = fullfile(fileparts(mfilename('fullpath')), '..', '..');
RESULTS = fullfile(BASE, 'results', 'task4');
OUT = fullfile(BASE, 'figures', 'task4');
if ~exist(OUT, 'dir'); mkdir(OUT); end

export_tikz = false; % set true after review

set(groot,'defaultTextInterpreter','latex');
set(groot,'defaultAxesTickLabelInterpreter','latex');
set(groot,'defaultLegendInterpreter','latex');

coeff_std = readtable(fullfile(RESULTS, 'modelA_coefficients_std.csv'));

df = coeff_std(~startsWith(coeff_std.term,'C(season)') & ~strcmp(coeff_std.term,'Intercept'), :);
df = df(~contains(df.term,'Var'), :);

keep_terms = {
    'age_z','week','num_judges',...
    'C(industry_grp)[T.Model]',...
    'C(industry_grp)[T.TV Personality]',...
    'C(industry_grp)[T.Comedian]',...
    'C(industry_grp)[T.Athlete]',...
    'C(industry_grp)[T.Other]',...
    'C(industry_grp)[T.Social Media Personality]',...
    'C(industry_grp)[T.Singer/Rapper]'}';

df = df(ismember(df.term, keep_terms), :);

disagree = abs(df.coef_J - df.coef_F_std);
[~, idx] = sort(disagree, 'descend');
df = df(idx, :);

labels = regexprep(df.term, '^C\\(industry_grp\\)\\[T\\.', '');
labels = regexprep(labels, '\\]$', '');
labels(strcmp(labels,'age_z')) = {'Age z'};
labels(strcmp(labels,'week')) = {'Week'};
labels(strcmp(labels,'num_judges')) = {'Num judges'};

colJ = [44,127,184]/255;
colF = [127,205,187]/255;
gray = [0.7,0.7,0.7];

fig = figure('Position',[100 100 680 460]);
hold on;

y = 1:height(df);

% Axis limits from CI range with padding
all_low = min([df.ci_low_J; df.ci_low_F_std]);
all_high = max([df.ci_high_J; df.ci_high_F_std]);
pad = 0.06 * (all_high - all_low + eps);
xlim([all_low - pad, all_high + pad]);

for i = 1:height(df)
    % Connector (not in legend)
    plot([df.coef_J(i), df.coef_F_std(i)], [i i], '-', 'Color', gray, ...
        'LineWidth', 0.8, 'HandleVisibility','off');

    % Judges CI (horizontal)
    errorbar(df.coef_J(i), i, df.coef_J(i)-df.ci_low_J(i), df.ci_high_J(i)-df.coef_J(i), ...
        'horizontal', 'o', 'Color', colJ, 'MarkerFaceColor', colJ, ...
        'LineWidth', 1.0, 'CapSize', 5);

    % Fans CI (horizontal)
    errorbar(df.coef_F_std(i), i, df.coef_F_std(i)-df.ci_low_F_std(i), df.ci_high_F_std(i)-df.coef_F_std(i), ...
        'horizontal', 's', 'Color', colF, 'MarkerFaceColor', colF, ...
        'LineWidth', 1.0, 'CapSize', 5);
end

% Truncate CI for Social Media Personality if outside limits
ix = strcmp(labels,'Social Media Personality');
if any(ix)
    i = find(ix,1);
    xl = xlim;
    % If CI exceeds limits, add arrowheads and note
    if df.ci_low_J(i) < xl(1) || df.ci_low_F_std(i) < xl(1)
        plot(xl(1), i, '<', 'Color', colJ, 'MarkerFaceColor', colJ, 'HandleVisibility','off');
    end
    if df.ci_high_J(i) > xl(2) || df.ci_high_F_std(i) > xl(2)
        plot(xl(2), i, '>', 'Color', colF, 'MarkerFaceColor', colF, 'HandleVisibility','off');
    end
    text(xl(2) - 0.02*(xl(2)-xl(1)), i, 'CI truncated', ...
        'HorizontalAlignment','right', 'FontSize', 8, 'Color', [0.3 0.3 0.3]);
end

xline(0, '--', 'Color', [0.6 0.6 0.6], 'LineWidth', 0.8);
set(gca,'YDir','reverse','YTick',y,'YTickLabel',labels,'FontName','Times New Roman');
grid on; box off;
ax = gca; ax.YGrid = 'on'; ax.XGrid = 'on'; ax.GridAlpha = 0.2;

xlabel('Effect size (standardized)','FontName','Times New Roman');
title('Key Fixed Effects: Judges vs Fans (standardized)','FontName','Times New Roman');
legend({'Judges','Fans'}, 'Location','northeastoutside');

exportgraphics(fig, fullfile(OUT,'Fig_FanVsJudge_dumbbell.pdf'));

if export_tikz
    matlab2tikz(fullfile(OUT,'Fig_FanVsJudge_dumbbell.tikz'), ...
        'width','\\figurewidth','height','\\figureheight');
end

close(fig);
