def eval_analog_sensor(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    val = min(max(float(comp.parameters.get("value", 0.5)), 0.0), 1.0)
    state.drive_analog("out", gnd + val * (vcc - gnd), r_out=100.0)
