function run = loadRun(base)
%LOADRUN Load one test run in the project data format (docs/data-format.md).
%   run = ctb.loadRun('data/processed/samsung_inr21700_30t/25degC/HPPC_25degC')
%   loads <base>.csv and <base>.json. The extension may be given or left out.
%
%   run is a struct with one column vector per data column
%   (run.time_s, run.voltage_V, run.current_A, ...) and run.meta holding the
%   metadata. Current is discharge-positive. Missing optional columns are
%   filled with NaN so later code can rely on every field existing.
%
%   Works in MATLAB (R2019b+) and GNU Octave (7+).

    base = regexprep(char(base), '\.(csv|json)$', '');
    csvFile = [base '.csv'];
    jsonFile = [base '.json'];
    assert(exist(csvFile, 'file') == 2, 'ctb:loadRun:noCsv', 'Missing %s', csvFile);
    assert(exist(jsonFile, 'file') == 2, 'ctb:loadRun:noJson', 'Missing %s', jsonFile);

    run = struct();
    run.meta = jsondecode(fileread(jsonFile));

    [names, data] = readNumericCsv(csvFile);
    for k = 1:numel(names)
        run.(names{k}) = data(:, k);
    end

    columns = {'time_s', 'voltage_V', 'current_A', 'charge_Ah', ...
               'temp_cell_degC', 'temp_ambient_degC'};
    n = size(data, 1);
    for k = 1:numel(columns)
        if ~isfield(run, columns{k})
            run.(columns{k}) = nan(n, 1);
        end
    end

    assert(all(diff(run.time_s) > 0), 'ctb:loadRun:time', ...
        'time_s must be strictly increasing in %s', csvFile);
end

function [names, data] = readNumericCsv(file)
% Header line with column names, then numeric rows. Empty fields -> NaN.
    fid = fopen(file, 'r');
    cleaner = onCleanup(@() fclose(fid));
    header = fgetl(fid);
    names = strtrim(strsplit(header, ','));
    fmt = repmat('%f', 1, numel(names));
    c = textscan(fid, fmt, 'Delimiter', ',', 'EmptyValue', NaN, ...
                 'CollectOutput', true);
    data = c{1};
end
