%OVERVIEWALL Plot every converted run of one cell and save PNGs to results/.
%   Run from the repo root after the Python converter (see README):
%     >> addpath matlab; overviewAll
%   Set CELL below to the folder name under data/processed/.

CELL = 'samsung_inr21700_30t';

procDir = fullfile('data', 'processed', CELL);
outDir = fullfile('results', 'overview', CELL);
if ~exist(outDir, 'dir'), mkdir(outDir); end

files = dir(fullfile(procDir, '**', '*.json'));
if isempty(files)
    error('No converted runs in %s. Run the Python converter first.', procDir);
end

summary = cell(numel(files), 1);
for k = 1:numel(files)
    base = fullfile(files(k).folder, files(k).name(1:end-5));
    run = ctb.loadRun(base);
    fig = ctb.plotRun(run, 'Visible', 'off');
    [~, name] = fileparts(base);
    print(fig, fullfile(outDir, [name '.png']), '-dpng', '-r120');
    close(fig);
    summary{k} = sprintf('%-45s %-12s %8.1f h  %6.3f Ah out', name, ...
        run.meta.test_type, run.time_s(end) / 3600, max(run.charge_Ah));
end
fprintf('%s\n', summary{:});
fprintf('Saved %d plots to %s\n', numel(files), outDir);
