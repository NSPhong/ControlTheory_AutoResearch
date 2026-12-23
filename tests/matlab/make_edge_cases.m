function make_edge_cases(folder)
%MAKE_EDGE_CASES Cac tinh huong hop le va khong hop le ma nguoi dung de gap.
sim = 'simulink/';

m = start('edge_ok'); % vecto cot, hang so, tin hieu roi rac
add_block([sim 'Sources/Constant'], [m '/U'], 'Value', 'Vref');
add_block([sim 'Continuous/State-Space'], [m '/SS'], 'A', 'A', 'B', 'B', 'C', 'C', 'D', '0', 'X0', '0');
add_block([sim 'Sources/Clock'], [m '/Clock']);
add_block([sim 'Discrete/Zero-Order Hold'], [m '/ZOH'], 'SampleTime', 'Ts');
wire(m, 'U', 'SS', 'ref'); sink(m, 'SS', 'y');
add_line(m, 'Clock/1', 'ZOH/1'); sink(m, 'ZOH', 'held');
finish(m, folder);

m = start('edge_mask'); % K dung o ngoai, nhung mask ben trong mang so khac va co cong ho
add_block([sim 'Sources/Constant'], [m '/U'], 'Value', 'K');
add_block([sim 'Ports & Subsystems/Subsystem'], [m '/Sub']);
s = [m '/Sub'];
delete_line(s, 'In1/1', 'Out1/1');
add_block([sim 'Math Operations/Gain'], [s '/G'], 'Gain', 'K');
add_block([sim 'Math Operations/Sum'], [s '/S'], 'Inputs', '++');
add_line(s, 'In1/1', 'G/1'); add_line(s, 'G/1', 'S/1'); add_line(s, 'S/1', 'Out1/1');
mask = Simulink.Mask.create(s);
mask.addParameter('Name', 'K', 'Prompt', 'K', 'Value', '7');
add_line(m, 'U/1', 'Sub/1'); sink(m, 'Sub', 'y');
finish(m, folder);

m = start('edge_goodmask'); % mask nhan dung bien K: hop le
add_block([sim 'Sources/Constant'], [m '/U'], 'Value', '1');
add_block([sim 'Ports & Subsystems/Subsystem'], [m '/Sub']);
s = [m '/Sub'];
delete_line(s, 'In1/1', 'Out1/1');
add_block([sim 'Math Operations/Gain'], [s '/G'], 'Gain', 'K');
add_line(s, 'In1/1', 'G/1'); add_line(s, 'G/1', 'Out1/1');
mask = Simulink.Mask.create(s);
mask.addParameter('Name', 'K', 'Prompt', 'K', 'Value', 'K');
add_block([sim 'Continuous/PID Controller'], [m '/PID'], 'P', 'K', 'I', '0', 'D', '0');
add_line(m, 'U/1', 'Sub/1'); add_line(m, 'Sub/1', 'PID/1'); sink(m, 'PID', 'y');
finish(m, folder);

m = start('edge_stop'); % dung som
add_block([sim 'Sources/Step'], [m '/U'], 'Time', '0.5', 'After', 'K');
add_block([sim 'Sinks/Stop Simulation'], [m '/Stop']);
wire(m, 'U', 'Stop', 'y');
finish(m, folder);
end

function m = start(m)
new_system(m);
set_param(m, 'MaxStep', '0.05');
end

function finish(m, folder)
save_system(m, fullfile(folder, [m '.slx']));
close_system(m);
end

function wire(m, from, to, name)
h = add_line(m, [from '/1'], [to '/1']);
set_param(h, 'Name', name);
ports = get_param([m '/' from], 'PortHandles');
set_param(ports.Outport, 'DataLogging', 'on');
end

function sink(m, from, name)
add_block('simulink/Sinks/Terminator', [m '/End_' name]);
wire(m, from, ['End_' name], name);
end
