function ge_run(specPath, modelDir, outDir)
%GE_RUN Chay mo phong chinh thuc theo spec.json va ghi ge_report.json.
%   Tham so chi lay tu spec.json; khong doc params.m.

spec = jsondecode(fileread(specPath));
params = asList(spec.parameters);
scenarios = asList(spec.scenarios);
addpath(modelDir);
cache = tempname; mkdir(cache);
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
cleanup = onCleanup(@() Simulink.fileGenControl('reset'));

names = cellfun(@(p) p.matlab_name, params, 'UniformOutput', false);
values = cellfun(@(p) rowIfVector(p.value), params, 'UniformOutput', false);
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
        for s = asRow(scenarios)
            if strcmp(s{1}.model, mdl), assignOverrides(s{1}); end
        end
        ws = get_param(mdl, 'ModelWorkspace');
        shadow = names(cellfun(@(n) ws.hasVariable(n), names));
        report.shadowed_params = [report.shadowed_params, asRow(shadow)];
        report.unconnected = [report.unconnected, unconnectedInputs(mdl)];
        report.literals = [report.literals, literalValues(mdl)];
        found = Simulink.findVars(mdl);
        used = [used, {found.Name}]; %#ok<AGROW>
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
    entry = struct('id', sc.id, 'ok', false, 'error', '', 'timed_out', false);
    if ~report.compile_ok
        entry.error = 'mo hinh khong bien dich duoc';
    else
        seeds = sc.seeds(:)';
        files = arrayfun(@(k) sprintf('signals_%d.csv', k), seeds, 'UniformOutput', false);
        if isempty(seeds), seeds = 0; files = {'signals.csv'}; end
        folder = fullfile(outDir, sc.id);
        if ~isfolder(folder), mkdir(folder); end
        try
            for k = 1:numel(seeds)
                entry.timed_out = runOnce(sc, names, values, seeds(k), fullfile(folder, files{k}));
                if entry.timed_out, break; end
            end
            entry.ok = ~entry.timed_out;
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

function timedOut = runOnce(sc, names, values, seed, file)
in = Simulink.SimulationInput(sc.model);
for i = 1:numel(names)
    in = in.setVariable(names{i}, values{i});
end
over = fieldnames(sc.overrides);
for i = 1:numel(over)
    in = in.setVariable(over{i}, rowIfVector(sc.overrides.(over{i})));
end
in = in.setVariable('ge_seed', seed);
in = in.setModelParameter('StopTime', num2str(sc.stop_time, 17), 'TimeOut', sc.timeout_s, ...
    'SignalLogging', 'on', 'SignalLoggingName', 'logsout', 'ReturnWorkspaceOutputs', 'on');
out = sim(in);
timedOut = strcmp(out.SimulationMetadata.ExecutionInfo.StopEvent, 'Timeout');
if timedOut, return; end
if ~isempty(out.ErrorMessage), error('ge:sim', '%s', out.ErrorMessage); end

outputs = cellstr(sc.outputs);
time = []; data = [];
for i = 1:numel(outputs)
    ts = findSignal(out, outputs{i});
    y = double(squeeze(ts.Data)); y = y(:); t = ts.Time(:);
    if numel(y) ~= numel(t)
        error('ge:signal', 'Tin hieu %s khong phai vo huong', outputs{i});
    end
    [t, keep] = unique(t, 'last'); y = y(keep);
    if isempty(time), time = t; end
    if isscalar(t)
        y = repmat(y, size(time));
    elseif ~isequal(t, time)
        y = interp1(t, y, time, 'linear', 'extrap');
    end
    data = [data, y]; %#ok<AGROW>
end
fid = fopen(file, 'w', 'n', 'UTF-8');
fprintf(fid, '%s\n', strjoin([{'time'}, asRow(outputs)], ','));
fprintf(fid, [strjoin(repmat({'%.12g'}, 1, 1 + size(data, 2)), ',') '\n'], [time, data]');
fclose(fid);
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

function list = unconnectedInputs(mdl)
list = {};
blocks = find_system(mdl, 'LookUnderMasks', 'none', 'FollowLinks', 'off', 'Type', 'Block');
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
    blocks = find_system(mdl, 'LookUnderMasks', 'none', 'BlockType', watch{w, 1});
    list = [list, scan(blocks, watch{w, 2})]; %#ok<AGROW>
end
pids = [find_system(mdl, 'LookUnderMasks', 'none', 'MaskType', 'PID 1dof'); ...
        find_system(mdl, 'LookUnderMasks', 'none', 'MaskType', 'PID 2dof')];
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

function assignOverrides(sc)
over = fieldnames(sc.overrides);
for i = 1:numel(over)
    if ~evalin('base', sprintf('exist(''%s'', ''var'')', over{i}))
        assignin('base', over{i}, rowIfVector(sc.overrides.(over{i})));
    end
end
end

function text = fullMessage(err)
text = err.message;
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

function v = rowIfVector(v)
if iscolumn(v), v = v.'; end
end
