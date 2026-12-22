function make_dc_motor(folder, variant)
%MAKE_DC_MOTOR Dung mo hinh dong co DC vong ho va vong kin PI cho kiem thu.
%   variant: good | literal_J | flipped_feedback | open_port | slow
for closed = [false true]
    if closed, mdl = 'dc_closed'; else, mdl = 'dc_open'; end
    new_system(mdl);
    set_param(mdl, 'Solver', 'ode45', 'MaxStep', '0.002', 'RelTol', '1e-8');
    J = 'J'; if strcmp(variant, 'literal_J'), J = '0.05'; end
    add_block('simulink/Sources/Constant', [mdl '/In'], 'Value', '1');
    add_block('simulink/Math Operations/Sum', [mdl '/Volt'], 'Inputs', '+-');
    add_block('simulink/Continuous/Transfer Fcn', [mdl '/Elec'], 'Numerator', '1', 'Denominator', '[L R]');
    add_block('simulink/Math Operations/Gain', [mdl '/Kt'], 'Gain', 'K');
    add_block('simulink/Continuous/Transfer Fcn', [mdl '/Mech'], 'Numerator', '1', 'Denominator', ['[' J ' b]']);
    add_block('simulink/Math Operations/Gain', [mdl '/Ke'], 'Gain', 'K');
    add_block('simulink/Sinks/Terminator', [mdl '/End']);
    link = @(a, b) add_line(mdl, a, b, 'autorouting', 'on');
    link('Volt/1', 'Elec/1'); link('Elec/1', 'Kt/1'); link('Kt/1', 'Mech/1');
    h = link('Mech/1', 'End/1'); link('Mech/1', 'Ke/1');
    if ~strcmp(variant, 'open_port'), link('Ke/1', 'Volt/2'); end
    if closed
        signs = '+-'; if strcmp(variant, 'flipped_feedback'), signs = '++'; end
        add_block('simulink/Math Operations/Sum', [mdl '/Err'], 'Inputs', signs);
        add_block('simulink/Math Operations/Gain', [mdl '/P'], 'Gain', 'Kp');
        add_block('simulink/Math Operations/Gain', [mdl '/I'], 'Gain', 'Ki');
        add_block('simulink/Continuous/Integrator', [mdl '/Int']);
        add_block('simulink/Math Operations/Sum', [mdl '/PI'], 'Inputs', '++');
        link('In/1', 'Err/1'); link('Mech/1', 'Err/2'); link('Err/1', 'P/1'); link('Err/1', 'I/1');
        link('I/1', 'Int/1'); link('P/1', 'PI/1'); link('Int/1', 'PI/2'); link('PI/1', 'Volt/1');
    else
        link('In/1', 'Volt/1');
    end
    set_param(h, 'Name', 'omega');
    port = get_param([mdl '/Mech'], 'PortHandles');
    set_param(port.Outport, 'DataLogging', 'on');
    save_system(mdl, fullfile(folder, [mdl '.slx']));
    close_system(mdl);
end
end
