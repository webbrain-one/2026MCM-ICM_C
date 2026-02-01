function paper_style(ax)
%PAPER_STYLE  Paper-friendly axis styling (white background, black axes).
% Usage:
%   paper_style()          % apply to gca
%   paper_style(gca)       % apply to a given axes
%   paper_style(axArray)   % apply to multiple axes

    if nargin == 0 || isempty(ax)
        ax = gca;
    end
    if numel(ax) > 1
        arrayfun(@paper_style, ax);
        return;
    end

    fig = ancestor(ax, 'figure');

    % --- Force white background ---
    set(fig, 'Color', 'w');
    set(ax,  'Color', 'w');

    % --- Black axes / ticks ---
    set(ax, 'Box', 'on', 'LineWidth', 1.0);
    set(ax, 'XColor', 'k', 'YColor', 'k', 'ZColor', 'k');
    ax.TickDir = 'out';
    ax.TickLength = [0.015 0.015];
    ax.Layer = 'top';

    % --- Font (pick one you like) ---
    set(ax, 'FontName', 'Times New Roman', 'FontSize', 11);

    % --- Light grid (not gray axes!) ---
    grid(ax, 'on');
    ax.XMinorGrid = 'on';
    ax.YMinorGrid = 'on';
    ax.GridColor = [0 0 0];
    ax.GridAlpha = 0.08;
    ax.MinorGridAlpha = 0.05;
end
