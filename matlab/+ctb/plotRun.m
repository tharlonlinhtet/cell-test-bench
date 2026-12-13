function fig = plotRun(run, varargin)
%PLOTRUN Quick-look plot of one run: voltage, current, charge and temperature.
%   fig = ctb.plotRun(ctb.loadRun(base))
%   fig = ctb.plotRun(run, 'Visible', 'off')   % e.g. for saving without a window
%
%   First thing to do with any new dataset: look at it before fitting anything.

    fig = figure('Name', titleOf(run), varargin{:});
    t_h = run.time_s / 3600;  % hours read better than seconds for long tests

    ax(1) = subplot(4, 1, 1);
    plot(t_h, run.voltage_V); grid on;
    ylabel('V_t [V]'); title(titleOf(run), 'Interpreter', 'none');

    ax(2) = subplot(4, 1, 2);
    plot(t_h, run.current_A); grid on;
    ylabel('I [A] (dis. +)');

    ax(3) = subplot(4, 1, 3);
    plot(t_h, run.charge_Ah); grid on;
    ylabel('Q_{out} [Ah]');

    ax(4) = subplot(4, 1, 4);
    plot(t_h, run.temp_cell_degC, t_h, run.temp_ambient_degC); grid on;
    ylabel('T [°C]'); xlabel('t [h]');
    legend('cell', 'ambient', 'Location', 'best');

    linkaxes(ax, 'x');
end

function s = titleOf(run)
    m = run.meta;
    s = sprintf('%s | %s | %s', m.cell, m.test_type, m.source_file);
end
