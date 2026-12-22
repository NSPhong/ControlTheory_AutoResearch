function ge_run(specPath, modelDir, outDir)
%GE_RUN Chay mo phong chinh thuc theo spec.json va ghi ge_report.json.
%   specPath la run_spec.json do engine sinh: gia tri tham so la bieu thuc MATLAB.
%   Khong doc params.m.

spec = jsondecode(fileread(specPath));
params = asList(spec.parameters);
scenarios = asList(spec.scenarios);
addpath(modelDir);
cache = tempname; mkdir(cache);
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
cleanup = onCleanup(@() Simulink.fileGenControl('reset'));

names = cellfun(@(p) p.matlab_name, params, 'UniformOutput', false);
values = cellfun(@(p) eval(p.value), params, 'UniformOutput', false);
for i = 1:numel(names)
    assignin('base', names{i}, values{i});
end
assignin('base', 'ge_seed', 0);

report = struct('matlab_release', version('-release'), 'compile_ok', true, ...
    'errors', {{}}, 'unconnected', {{}}, 'unused_params', {{}}, ...
    'shadowed_params', {{}}, 'literals', {{}}, 'scenarios', {{}});

used = {};
models = unique(cellfun(@(s) s.model, scenarios, 'UniformOutput', false));
for i = 1:numel(models)
    mdl = models{i};
    try
        load_system(fullfile(modelDir, [mdl '.slx']));
        ws = get_param(mdl, 'ModelWorkspace');
        shadow = names(cellfun(@(n) ws.hasVariable(n), names));
        report.shadowed_params = [report.shadowed_params, asRow(shadow)];
        report.unconnected = [report.unconnected, unconnectedInputs(mdl)];
        report.literals = [report.literals, literalValues(mdl)];
        found = Simulink.findVars(mdl);
        kind = {found.SourceType};
        used = [used, {found(strcmp(kind, 'base workspace')).Name}]; %#ok<AGROW>
        report.shadowed_params = [report.shadowed_params, maskShadows(found(strcmp(kind, 'mask workspace')), names)];
    catch err
        report.compile_ok = false;
        report.errors{end+1} = sprintf('%s: %s', mdl, fullMessage(err));
    end
end
if report.compile_ok
    report.unused_params = asRow(setdiff(names, used));
end

for i = 1:numel(scenarios)
    sc = scenarios{i};
    entry = struct('id', sc.id, 'ok', false, 'error', '', 'timed_out', false, 'stopped_early', false);
    if ~report.compile_ok
        entry.error = 'mo hinh khong bien dich duoc';
    else
        seeds = sc.seeds(:)';
        suffix = arrayfun(@(k) sprintf('.seed%d.csv', k), seeds, 'UniformOutput', false);
        if isempty(seeds), seeds = 0; suffix = {'.csv'}; end
        folder = fullfile(outDir, sc.id);
        if ~isfolder(folder), mkdir(folder); end
        try
            for k = 1:numel(seeds)
                stop = runOnce(sc, names, values, seeds(k), folder, suffix{k});
                entry.timed_out = strcmp(stop, 'Timeout');
                entry.stopped_early = ~entry.timed_out && ~strcmp(stop, 'ReachedStopTime');
                if entry.timed_out || entry.stopped_early, break; end
            end
            entry.ok = ~entry.timed_out && ~entry.stopped_early;
        catch err
            entry.error = fullMessage(err);
        end
    end
    report.scenarios{end+1} = entry;
end

fid = fopen(fullfile(outDir, 'ge_report.json'), 'w', 'n', 'UTF-8');
fwrite(fid, jsonencode(report, 'PrettyPrint', true), 'char');
fclose(fid);
end

function stop = runOnce(sc, names, values, seed, folder, suffix)
in = Simulink.SimulationInput(sc.model);
for i = 1:numel(names)
    in = in.setVariable(names{i}, values{i});
end
over = fieldnames(sc.overrides);
for i = 1:numel(over)
    in = in.setVariable(over{i}, eval(sc.overrides.(over{i})));
end
in = in.setVariable('ge_seed', seed);
in = in.setModelParameter('StopTime', num2str(sc.stop_time, 17), 'TimeOut', sc.timeout_s, ...
    'SignalLogging', 'on', 'SignalLoggingName', 'logsout', 'ReturnWorkspaceOutputs', 'on');
out = sim(in);
stop = out.SimulationMetadata.ExecutionInfo.StopEvent;
if strcmp(stop, 'Timeout'), return; end
if ~isempty(out.ErrorMessage), error('ge:sim', '%s', out.ErrorMessage); end

outputs = cellstr(sc.outputs);
for i = 1:numel(outputs)
    [t, y] = samples(findSignal(out, outputs{i}), outputs{i}, sc.stop_time);
    fid = fopen(fullfile(folder, [outputs{i} suffix]), 'w', 'n', 'UTF-8');
    fprintf(fid, 'time,%s\n', outputs{i});
    fprintf(fid, '%.12g,%.12g\n', [t, y]');
    fclose(fid);
end
end

function [t, y] = samples(ts, name, stopTime)
%SAMPLES Giu nguyen moc thoi gian cua tung tin hieu; tin hieu roi rac ghi thanh bac thang.
y = double(squeeze(ts.Data)); y = y(:); t = ts.Time(:);
if numel(y) ~= numel(t)
    error('ge:signal', 'Tin hieu %s khong phai vo huong', name);
end
held = isscalar(t) || strcmp(ts.DataInfo.Interpolation.Name, 'zoh');
if held
    n = numel(t);
    t = [repelem(t, [1; 2 * ones(n - 1, 1)]); stopTime];
    y = [repelem(y, [2 * ones(n - 1, 1); 1]); y(end)];
end
end

function ts = findSignal(out, name)
if any(strcmp(out.who, 'logsout'))
    element = out.logsout.find('Name', name);
    if element.numElements > 0
        ts = element.getElement(1).Values;
        return;
    end
end
if any(strcmp(out.who, name)) && isa(out.get(name), 'timeseries')
    ts = out.get(name);
    return;
end
error('ge:signal', 'Khong tim thay tin hieu duoc ghi ten "%s"', name);
end

function list = maskShadows(vars, names)
%MASKSHADOWS Tham so mask trung ten voi dac ta nhung khong nhan dung bien do.
list = {};
for i = 1:numel(vars)
    if ~ismember(vars(i).Name, names), continue; end
    block = vars(i).Source;
    try
        if ~strcmp(get_param(block, 'LinkStatus'), 'none'), continue; end
        text = strtrim(get_param(block, vars(i).Name));
    catch
        text = '';
    end
    if ~strcmp(text, vars(i).Name)
        list{end+1} = sprintf('%s (mask cua %s)', vars(i).Name, strrep(block, newline, ' ')); %#ok<AGROW>
    end
end
end

function list = unconnectedInputs(mdl)
list = {};
blocks = find_system(mdl, 'LookUnderMasks', 'all', 'FollowLinks', 'off', 'MatchFilter', @Simulink.match.activeVariants, 'Type', 'Block');
for i = 1:numel(blocks)
    links = get_param(blocks{i}, 'PortConnectivity');
    if any(arrayfun(@(p) isequal(p.SrcBlock, -1), links))
        list{end+1} = strrep(blocks{i}, newline, ' '); %#ok<AGROW>
    end
end
end

function list = literalValues(mdl)
list = {};
watch = {'Gain', {'Gain'}; 'Constant', {'Value'}; 'TransferFcn', {'Numerator', 'Denominator'}};
for w = 1:size(watch, 1)
    blocks = find_system(mdl, 'LookUnderMasks', 'all', 'FollowLinks', 'off', 'MatchFilter', @Simulink.match.activeVariants, 'BlockType', watch{w, 1});
    list = [list, scan(blocks, watch{w, 2})]; %#ok<AGROW>
end
pids = [find_system(mdl, 'LookUnderMasks', 'all', 'FollowLinks', 'off', 'MatchFilter', @Simulink.match.activeVariants, 'MaskType', 'PID 1dof'); ...
        find_system(mdl, 'LookUnderMasks', 'all', 'FollowLinks', 'off', 'MatchFilter', @Simulink.match.activeVariants, 'MaskType', 'PID 2dof')];
list = [list, scan(pids, {'P', 'I', 'D'})];
end

function list = scan(blocks, fields)
list = {};
for i = 1:numel(blocks)
    for f = 1:numel(fields)
        text = get_param(blocks{i}, fields{f});
        numbers = str2double(regexp(text, '(?<![A-Za-z_0-9.])(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?', 'match'));
        if any(~ismember(numbers, [0 1]))
            list{end+1} = sprintf('%s/%s=%s', strrep(blocks{i}, newline, ' '), fields{f}, text); %#ok<AGROW>
        end
    end
end
end

function text = fullMessage(err)
text = sprintf('[%s] %s', err.identifier, err.message);
for i = 1:numel(err.cause)
    text = [text ' | ' fullMessage(err.cause{i})]; %#ok<AGROW>
end
text = strrep(text, newline, ' ');
end

function c = asList(x)
if isstruct(x), c = num2cell(x); else, c = x; end
c = c(:)';
end

function c = asRow(x)
c = reshape(x, 1, []);
end
