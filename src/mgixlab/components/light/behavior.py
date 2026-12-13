def eval_light_sensor(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    lux = min(max(float(comp.parameters.get("lux", 500.0)), 0.0), 1000.0)
    state.drive_analog("out", gnd + (lux / 1000.0) * (vcc - gnd), r_out=100.0)
