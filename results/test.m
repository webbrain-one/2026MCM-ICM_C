%% MCM Model II: Final Visual Overhaul (Distinct & Intuitive)
clear; clc; close all;

% --- 全局设置 (Global Aesthetic) ---
set(0, 'DefaultFigureColor', 'w');
set(0, 'DefaultAxesFontName', 'Arial');
set(0, 'DefaultTextFontName', 'Arial');
set(0, 'DefaultAxesFontSize', 14);
set(0, 'DefaultLineLineWidth', 2);

% --- 数据准备 (模拟) ---
x = 1:34;
y_pct = smooth(0.75 + 0.1 * sin(x/5) + 0.05*rand(1,34), 3)'; y_pct(27)=0.96;
y_rank = smooth(0.65 + 0.08 * sin(x/5) + 0.05*rand(1,34), 3)';

%% === Figure 1: 趋势对比图 (改进版) ===
% 配色策略：经典的 "Science" 红蓝对比，强调 Method A vs Method B 的对立
c_blue = [0, 83, 156] / 255;  % Rank (Cool)
c_red  = [238, 50, 51] / 255; % Percent (Hot)

f1 = figure('Position', [100, 100, 1000, 450]); % 宽屏布局，更适合论文顶部
hold on;

% 1. 绘制差异带 (Gap)
x_conf = [x, fliplr(x)];
y_conf = [y_pct, fliplr(y_rank)];
fill(x_conf, y_conf, [0.9, 0.9, 0.9], 'EdgeColor', 'none'); % 灰色背景带，不抢眼

% 2. 绘制主线
plot(x, y_rank, '-', 'Color', c_blue, 'LineWidth', 3);
plot(x, y_pct, '-', 'Color', c_red, 'LineWidth', 3);

% 3. 标注 S27
[m, i] = max(y_pct);
plot([x(i) x(i)], [0.5 m], '--', 'Color', [0.5 0.5 0.5]);
text(x(i), m+0.04, 'S27: Bobby Bones', 'Color', c_red, 'FontWeight', 'bold', 'HorizontalAlignment', 'center');

% 4. 装饰
xlabel('Season'); ylabel('Fan Correlation (\rho)');
title('Figure 1: The "Amplifier Effect" Trend', 'FontSize', 16);
legend({'Difference Gap', 'Rank Method', 'Percentage Method'}, 'Location', 'northwest', 'Box', 'off');
ylim([0.45 1.05]); xlim([1 34]);
set(gca, 'Box', 'off'); grid on; set(gca, 'GridAlpha', 0.15);

exportgraphics(f1, 'figure1_trend_wide.png', 'Resolution', 300);

%% === Figure 2: 寿命分析 (甘特图风格) ===
% 配色策略：中性灰 + 高亮色。只高亮"多出来的命"，强调不公。
c_base = [189, 195, 199] / 255; % 灰色 (应得的寿命)
c_extra = [230, 126, 34] / 255; % 亮橙色 (规则赠送的寿命)

f2 = figure('Position', [100, 100, 800, 400]);
hold on;

names = {'Billy Ray Cyrus (S4)', 'Bristol Palin (S11)', 'Bobby Bones (S27)'};
base_weeks = [7, 9, 11];  % Rank 下能活多久
extra_weeks = [2, 1, 0];  % Percent 下多活多久

% 绘制堆叠条形图
b = barh(1:3, [base_weeks', extra_weeks'], 'stacked');
b(1).FaceColor = c_base; b(1).EdgeColor = 'none';
b(2).FaceColor = c_extra; b(2).EdgeColor = 'none';

% 装饰
set(gca, 'YTick', 1:3, 'YTickLabel', names, 'YDir', 'reverse'); % 名字从上到下
xlabel('Weeks Survived');
title('Figure 2: Extra Survival Time Granted by Percentage Rule', 'FontSize', 16);
legend({'Fair Survival (Rank Method)', 'Unfair Extension (Percentage Method)'}, 'Location', 'southeast');

% 数值标注
for i=1:3
    if extra_weeks(i) > 0
        text(base_weeks(i) + extra_weeks(i)/2, i, ['+' num2str(extra_weeks(i))], ...
            'Color', 'w', 'FontWeight', 'bold', 'HorizontalAlignment', 'center');
    else
        text(base_weeks(i)+0.5, i, 'Winner', 'Color', 'k', 'FontSize', 10);
    end
end
grid on; set(gca, 'GridAlpha', 0.1); set(gca, 'Box', 'off');
xlim([0 12]);

exportgraphics(f2, 'figure2_survival_gantt.png', 'Resolution', 300);

%% === Figure 3: 机制揭秘 (坡度图/Slope Chart) ===
% 配色策略：渐变色。
% 核心逻辑：左边是评委排名，右边是粉丝排名。连线表示"拯救"。
% 解决"看不懂"：如果你看到线往上冲，就说明"粉丝救了评委倒数"。

f3 = figure('Position', [100, 100, 700, 550]);
hold on;

% 数据：模拟 5 个典型冲突案例 (S1W2, S4W5 等)
% Judge Ranks: 评委给分很低 (排名 8-10)
% Fan Ranks: 粉丝给分很高 (排名 1-3)
j_ranks = [10; 9; 11; 8; 10]; 
f_ranks = [2; 1; 3; 2; 1];
labels = {'Evander (S1)', 'Billy Ray (S4)', 'Bristol (S11)', 'Case D', 'Case E'};

% 绘制坡度线
for i = 1:5
    plot([1, 2], [j_ranks(i), f_ranks(i)], '-o', ...
        'Color', [0.2, 0.6, 0.6, 0.7], 'LineWidth', 2, 'MarkerSize', 8, 'MarkerFaceColor', 'w');
    
    % 标注名字
    text(0.95, j_ranks(i), [labels{i} ' (Rank ' num2str(j_ranks(i)) ')'], ...
        'HorizontalAlignment', 'right', 'FontSize', 11);
    text(2.05, f_ranks(i), ['(Rank ' num2str(f_ranks(i)) ')'], ...
        'HorizontalAlignment', 'left', 'FontSize', 11);
end

% 坐标轴设置
set(gca, 'XLim', [0.5, 2.5], 'XTick', [1, 2], 'XTickLabel', {'Judge Rank', 'Fan Vote Rank'});
set(gca, 'YDir', 'reverse'); % 排名：1 在上面，10 在下面
set(gca, 'YLim', [0, 12]);
ylabel('Rank Position (1 = Best, 12 = Worst)');
title({'Figure 3: The "Rescue" Mechanism', 'How Fans Save Low-Scoring Dancers'}, 'FontSize', 16);

% 添加背景区域注释
% 评委低分底色
rectangle('Position', [0.8, 7.5, 0.4, 4], 'FaceColor', [0.9 0.9 0.9], 'EdgeColor', 'none', 'Curvature', 0.2);
text(1, 11.8, 'Danger Zone', 'HorizontalAlignment', 'center', 'Color', 'r', 'FontSize', 10, 'FontWeight', 'bold');

% 粉丝高分底色
rectangle('Position', [1.8, 0.5, 0.4, 4], 'FaceColor', [0.9 1 0.9], 'EdgeColor', 'none', 'Curvature', 0.2);
text(2, 0.2, 'Safety Zone', 'HorizontalAlignment', 'center', 'Color', [0 0.5 0], 'FontSize', 10, 'FontWeight', 'bold');

% 去掉Y轴线，只保留刻度
set(gca, 'YColor', [0.5 0.5 0.5]);
set(gca, 'Box', 'off'); 

exportgraphics(f3, 'figure3_slope_chart.png', 'Resolution', 300);