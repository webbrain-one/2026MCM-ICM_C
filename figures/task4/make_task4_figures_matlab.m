% MATLAB re-creation of key Task 4 figures (Fig11–Fig14)
% Run this script from anywhere; BASE resolves to the repo root.

BASE = fullfile(fileparts(mfilename('fullpath')), '..', '..');
RESULTS = fullfile(BASE, 'results', 'task4');
OUT = fullfile(BASE, 'figures', 'task4');
if ~exist(OUT, 'dir'); mkdir(OUT); end

coeff = readtable(fullfile(RESULTS, 'modelA_coefficients.csv'));
coeff_std = readtable(fullfile(RESULTS, 'modelA_coefficients_std.csv'));
pro_eff = readtable(fullfile(RESULTS, 'modelA_pro_effects.csv'));
season_cv = readtable(fullfile(RESULTS, 'season_cv.csv'));

% Colors (match fig1 v3)
colJ = [44,127,184] / 255;   % #2C7FB8
colF = [127,205,187] / 255;  % #7FCDBB
gray = [0.6, 0.6, 0.6];

%% Fig11: Key Fixed Effects Dumbbell (standardized)
keep_terms = {
    'age_z','week','num_judges',...
    'C(industry_grp)[T.Model]',...
    'C(industry_grp)[T.TV Personality]',...
    'C(industry_grp)[T.Comedian]',...
    'C(industry_grp)[T.Athlete]',...
    'C(industry_grp)[T.Other]',...
    'C(industry_grp)[T.Social Media Personality]',...
    'C(industry_grp)[T.Singer/Rapper]'}';

df = coeff_std(~startsWith(coeff_std.term,'C(season)') & ~strcmp(coeff_std.term,'Intercept'), :);
df = df(~endsWith(df.term,' Var'), :);
df = df(ismember(df.term, keep_terms), :);

rankv = max(abs(df.coef_J), abs(df.coef_F_std));
[~, idx] = sort(rankv, 'descend');
df = df(idx, :);

labels = regexprep(df.term, '^C\\(industry_grp\\)\\[T\\.', '');
labels = regexprep(labels, '\\]$', '');
labels(strcmp(labels,'age_z')) = {'Age z'};
labels(strcmp(labels,'week')) = {'Week'};
labels(strcmp(labels,'num_judges')) = {'Num judges'};

fig = figure('Position',[100 100 680 460]);
hold on;
for i = 1:height(df)
    y = i;
    plot([df.coef_J(i) df.coef_F_std(i)], [y y], '-', 'Color', gray, 'LineWidth', 0.8);
    errorbar(df.coef_J(i), y, df.coef_J(i)-df.ci_low_J(i), df.ci_high_J(i)-df.coef_J(i), ...
        'o', 'Color', colJ, 'MarkerFaceColor', colJ, 'CapSize', 4, 'LineWidth', 1.0);
    errorbar(df.coef_F_std(i), y, df.coef_F_std(i)-df.ci_low_F_std(i), df.ci_high_F_std(i)-df.coef_F_std(i), ...
        's', 'Color', colF, 'MarkerFaceColor', colF, 'CapSize', 4, 'LineWidth', 1.0);
end
xline(0, '--', 'Color', gray, 'LineWidth', 0.8);
set(gca,'YDir','reverse','YTick',1:height(df),'YTickLabel',labels);
grid on; grid minor; box on;
xlabel('Effect size (standardized)');
title('Key Fixed Effects: Judges vs Fans (standardized)');
legend({'Judge vs Fan','Judges','Fans'}, 'Location','eastoutside');
exportgraphics(fig, fullfile(OUT,'Fig11_key_fixed_effects_dumbbell_std_matlab.png'), 'Resolution', 300);
exportgraphics(fig, fullfile(OUT,'Fig11_key_fixed_effects_dumbbell_std_matlab.pdf'));
close(fig);

%% Fig12: Random-effect Variance Components (Pro vs Celebrity)
df = coeff(ismember(coeff.term, {'pro_name Var','celebrity Var'}), :);
[~, order] = ismember({'pro_name Var','celebrity Var'}, df.term);
df = df(order,:);

labels = {'Pro variance','Celebrity variance'};
j = df.coef_J; f = df.coef_F;
j_low = max(df.ci_low_J, 0);
f_low = max(df.ci_low_F, 0);
j_err = [j - j_low, df.ci_high_J - j];
f_err = [f - f_low, df.ci_high_F - f];

fig = figure('Position',[100 100 600 380]);
x = 1:2; w = 0.35;
hold on;
bar(x - w/2, j, w, 'FaceColor', colJ);
bar(x + w/2, f, w, 'FaceColor', colF);
errorbar(x - w/2, j, j_err(:,1), j_err(:,2), 'k.', 'CapSize', 6);
errorbar(x + w/2, f, f_err(:,1), f_err(:,2), 'k.', 'CapSize', 6);
set(gca,'XTick',x,'XTickLabel',labels);
ylabel('Variance component');
title('Random-effect Variance Components (Pro vs Celebrity)');
grid on; box on;
legend({'Judges','Fans'}, 'Location','eastoutside');
exportgraphics(fig, fullfile(OUT,'Fig12_variance_components_grouped_matlab.png'), 'Resolution', 300);
exportgraphics(fig, fullfile(OUT,'Fig12_variance_components_grouped_matlab.pdf'));
close(fig);

%% Fig13: Alignment of Pro Effects (bubble size = n_pro)
fig = figure('Position',[100 100 620 500]);
hold on;
main = pro_eff.n_pro >= 20;
faint = pro_eff.n_pro < 20;
scatter(pro_eff.re_J(faint), pro_eff.re_F(faint), 15, [0.75 0.75 0.75], 'filled', 'MarkerFaceAlpha', 0.25);
sizes = 20 + 2.5 * sqrt(max(pro_eff.n_pro(main),1));
scatter(pro_eff.re_J(main), pro_eff.re_F(main), sizes, colJ, 'filled', 'MarkerEdgeColor', 'w', 'MarkerFaceAlpha', 0.75);
xline(0, '--', 'Color', gray, 'LineWidth', 0.8);
yline(0, '--', 'Color', gray, 'LineWidth', 0.8);
xlabel('Pro effect (Judges)');
ylabel('Pro effect (Fans)');
title('Alignment of Pro Effects: Judges vs Fans (bubble size = n_pro)');
grid on; box on;
exportgraphics(fig, fullfile(OUT,'Fig13_pro_effects_alignment_matlab.png'), 'Resolution', 300);
exportgraphics(fig, fullfile(OUT,'Fig13_pro_effects_alignment_matlab.pdf'));
close(fig);

%% Fig14: Season CV Heatmap (z-scored)
df = sortrows(season_cv, 'season');
metrics = {'rmse_judge','rmse_fan','elim_consistency_judge','elim_consistency_fan'};
Z = df{:,metrics};
Z = (Z - mean(Z,1)) ./ std(Z,0,1);

fig = figure('Position',[100 100 640 460]);
imagesc(Z);
colormap(redbluecmap(256));
colorbar;
set(gca,'YTick',1:height(df),'YTickLabel',df.season, ...
    'XTick',1:numel(metrics),'XTickLabel',metrics, 'XTickLabelRotation',30);
ylabel('Season');
title('Season-blocked Validation: RMSE and Elimination Consistency');
cb = colorbar; ylabel(cb, 'standardized metric (z)');
box on;
exportgraphics(fig, fullfile(OUT,'Fig14_season_cv_heatmap_matlab.png'), 'Resolution', 300);
exportgraphics(fig, fullfile(OUT,'Fig14_season_cv_heatmap_matlab.pdf'));
close(fig);

% Helper: red-blue diverging colormap (fallback if not present)
function cmap = redbluecmap(m)
    if nargin < 1; m = 256; end
    r = [0.8 1 1];
    b = [1 1 0.8];
    cmap = [linspace(b(1),1,m/2)', linspace(b(2),1,m/2)', linspace(b(3),1,m/2)'; ...
            linspace(1,r(1),m/2)', linspace(1,r(2),m/2)', linspace(1,r(3),m/2)'];
end
