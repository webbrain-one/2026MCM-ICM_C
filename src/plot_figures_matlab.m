% Figure generation for data/cleaned/cleaned_long_weekly.csv (paper + presentation)
% Usage (MATLAB): run('scripts/plot_figures_matlab.m')

clear; clc;

dataPath = fullfile('data', 'cleaned', 'cleaned_long_weekly.csv');
outDir = fullfile('figures');

T = readtable(dataPath);

% Base table: one row per celebrity-season
[~, ia] = unique(T(:, {'season','celebrity_name'}), 'rows', 'stable');
base = T(ia, :);

% Last-week rows per celebrity-season
Tsorted = sortrows(T, {'season','celebrity_name','week'});
[~, ia_last] = unique(Tsorted(:, {'season','celebrity_name'}), 'rows', 'last');
last = Tsorted(ia_last, :);

G = groupsummary(T, {'season','celebrity_name'}, 'mean', 'judge_total');
G.Properties.VariableNames{'mean_judge_total'} = 'judge_total_mean';
agg = innerjoin(base, G(:, {'season','celebrity_name','judge_total_mean'}), ...
    'Keys', {'season','celebrity_name'});

make_all_version('paper', base, last, agg, T, outDir);
make_all_version('presentation', base, last, agg, T, outDir);

function make_all_version(version, base, last, agg, T, outDir)
    if strcmp(version, 'paper')
        fontName = 'Times New Roman';
        fontSize = 9;
        lineWidth = 1.0;
        dpi = 300;
    else
        fontName = 'Arial';
        fontSize = 12;
        lineWidth = 1.5;
        dpi = 220;
    end

    outPath = fullfile(outDir, version);
    if ~exist(outPath, 'dir')
        mkdir(outPath);
    end

    fig1_age_distribution(base, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig2_judge_total_by_week(T, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig3_judge_total_vs_exit_week(last, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig4_industry_vs_placement(base, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig5_status_share(base, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig6_exit_week_by_season(base, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig7_correlation_heatmap(agg, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig8_scatter_matrix(agg, version, outPath, fontName, fontSize, lineWidth, dpi);
    fig9_season_correlation_bar(agg, version, outPath, fontName, fontSize, lineWidth, dpi);
end

function apply_axes_style(ax, fontName, fontSize)
    ax.FontName = fontName;
    ax.FontSize = fontSize;
    grid(ax, 'on');
    ax.GridLineStyle = '--';
    ax.GridAlpha = 0.35;
    ax.LineWidth = 0.8;
end

function save_fig(fig, outPath, name, dpi)
    pngPath = fullfile(outPath, [name, '.png']);
    pdfPath = fullfile(outPath, [name, '.pdf']);
    exportgraphics(fig, pngPath, 'Resolution', dpi);
    exportgraphics(fig, pdfPath);
    close(fig);
end

function fig1_age_distribution(base, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 620 380]);
    ages = base.celebrity_age_during_season;
    histogram(ages, 15, 'Normalization','pdf', 'FaceColor',[0.42 0.56 0.75], ...
        'FaceAlpha',0.6, 'EdgeColor','w', 'LineWidth',0.5);
    hold on;
    [f, xi] = ksdensity(ages);
    plot(xi, f, 'Color',[0.12 0.31 0.47], 'LineWidth',1.8);
    title('Age Distribution of Celebrities');
    xlabel('Age during season');
    ylabel('Density');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    legend('Histogram','KDE','Location','northeast');
    save_fig(fig, outPath, 'Fig1_age_distribution', dpi);
end

function fig2_judge_total_by_week(T, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 620 380]);
    SW = groupsummary(T, {'season','week'}, 'mean', 'judge_total');
    seasons = unique(SW.season);
    cmap = lines(12);
    hold on;
    for i = 1:numel(seasons)
        sub = SW(SW.season == seasons(i), :);
        plot(sub.week, sub.mean_judge_total, 'Color', [cmap(mod(i-1,12)+1,:) 0.5], ...
            'LineWidth',1.0);
    end
    overall = groupsummary(T, 'week', 'mean', 'judge_total');
    plot(overall.week, overall.mean_judge_total, 'k-', 'LineWidth',2.0);
    title('Judge Total by Week (Season Lines)');
    xlabel('Week');
    ylabel('Average judge total');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    xticks(unique(T.week));
    legend('Season lines','Overall mean','Location','northwest');
    save_fig(fig, outPath, 'Fig2_judge_total_by_week', dpi);
end

function fig3_judge_total_vs_exit_week(last, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 620 380]);
    x = last.exit_week_inferred;
    y = last.judge_total;
    scatter(x, y, 28, [0.30 0.47 0.66], 'filled', 'MarkerFaceAlpha',0.7);
    hold on;
    p = polyfit(x, y, 1);
    xline = linspace(min(x), max(x), 100);
    yline = polyval(p, xline);
    plot(xline, yline, 'Color',[0.89 0.34 0.34], 'LineWidth',2.0);
    title('Judge Total vs Exit Week');
    xlabel('Exit week (inferred)');
    ylabel('Judge total (last week)');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    legend('Data','Linear fit','Location','northwest');
    save_fig(fig, outPath, 'Fig3_judge_total_vs_exit_week', dpi);
end

function fig4_industry_vs_placement(base, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 650 400]);
    [industryCounts, industryNames] = groupcounts(base.celebrity_industry);
    [~, order] = sort(industryCounts, 'descend');
    topN = min(8, numel(order));
    topIndustries = industryNames(order(1:topN));
    industryGroup = base.celebrity_industry;
    industryGroup(~ismember(industryGroup, topIndustries)) = {'Other'};
    base.industry_group = industryGroup;
    groups = categories(categorical(base.industry_group));
    placement = base.placement;
    boxplot(placement, industryGroup, 'Colors',[0.30 0.47 0.66], 'Symbol','');
    title('Placement by Celebrity Industry');
    xlabel('Industry (top groups)');
    ylabel('Placement (lower is better)');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    ax.XTickLabelRotation = 25;
    save_fig(fig, outPath, 'Fig4_industry_vs_placement', dpi);
end

function fig5_status_share(base, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 580 360]);
    [counts, labels] = groupcounts(base.status);
    pct = counts / sum(counts) * 100;
    bar(categorical(labels), pct, 'FaceColor',[0.45 0.72 0.70]);
    title('Status Share of Celebrities');
    xlabel('Status');
    ylabel('Share (%)');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    for i = 1:numel(pct)
        text(i, pct(i) + 0.8, sprintf('%.1f%%', pct(i)), ...
            'HorizontalAlignment','center','FontSize',fontSize-1);
    end
    save_fig(fig, outPath, 'Fig5_status_share', dpi);
end

function fig6_exit_week_by_season(base, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 720 420]);
    seasonCat = categorical(base.season);
    boxplot(base.exit_week_inferred, seasonCat, 'Colors',[0.89 0.34 0.34], 'Symbol','');
    title('Exit Week Distribution by Season');
    xlabel('Season');
    ylabel('Exit week (inferred)');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    ax.XTickLabelRotation = 90;
    save_fig(fig, outPath, 'Fig6_exit_week_by_season', dpi);
end

function fig7_correlation_heatmap(agg, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 640 480]);
    cols = {'celebrity_age_during_season','judge_total_mean','placement','exit_week_inferred','num_judges'};
    data = agg(:, cols);
    X = table2array(data);
    R = corrcoef(X, 'Rows','pairwise');
    imagesc(R, [-1 1]);
    colormap('parula');
    colorbar;
    labels = {'Age','Judge total','Placement','Exit week','Judges'};
    xticks(1:numel(labels)); yticks(1:numel(labels));
    xticklabels(labels); yticklabels(labels);
    xtickangle(35);
    title('Correlation Heatmap (Per Celebrity-Season)');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    for i = 1:numel(labels)
        for j = 1:numel(labels)
            text(j, i, sprintf('%.2f', R(i,j)), 'HorizontalAlignment','center', ...
                'FontSize', fontSize-1, 'Color','k');
        end
    end
    save_fig(fig, outPath, 'Fig7_correlation_heatmap', dpi);
end

function fig8_scatter_matrix(agg, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 680 680]);
    cols = {'celebrity_age_during_season','judge_total_mean','placement','exit_week_inferred'};
    X = table2array(agg(:, cols));
    plotmatrix(X);
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    sgtitle('Pairwise Relationships (Per Celebrity-Season)');
    save_fig(fig, outPath, 'Fig8_scatter_matrix', dpi);
end

function fig9_season_correlation_bar(agg, version, outPath, fontName, fontSize, lineWidth, dpi)
    fig = figure('Visible','off','Position',[100 100 700 380]);
    seasons = unique(agg.season);
    corrVals = [];
    seasonVals = [];
    for i = 1:numel(seasons)
        sub = agg(agg.season == seasons(i), :);
        if height(sub) >= 3
            r = corr(sub.exit_week_inferred, sub.judge_total_mean, 'Rows','pairwise');
            if isfinite(r)
                seasonVals(end+1) = seasons(i); %#ok<AGROW>
                corrVals(end+1) = r; %#ok<AGROW>
            end
        end
    end
    [seasonVals, idx] = sort(seasonVals);
    corrVals = corrVals(idx);
    bar(string(seasonVals), corrVals, 'FaceColor',[0.35 0.65 0.31]);
    hold on; yline(0, 'k-'); hold off;
    title('Season-level Correlation: Mean Judge Total vs Exit Week');
    xlabel('Season');
    ylabel('Pearson correlation');
    ax = gca; apply_axes_style(ax, fontName, fontSize);
    ax.XTickLabelRotation = 90;
    ylim([-1 1]);
    save_fig(fig, outPath, 'Fig9_season_correlation_bar', dpi);
end
