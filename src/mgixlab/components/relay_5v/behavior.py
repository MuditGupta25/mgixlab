def eval_relay_5v(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    vin = state.node_voltage("in", default=0.0)
    r_coil = max(float(comp.parameters.get("coil_resistance", 70.0)), 1.0)
    state.stamp_conductance("vcc", "gnd", 1.0 / r_coil)
    powered = (vcc - gnd) >= 3.5
    trig = (vin - gnd) < 1.5 if comp.parameters.get("active_low", False) else (vin - gnd) >= 2.5
    energized = powered and trig
    state.stamp_conductance("com", "no", 1e4 if energized else 1e-11)
    state.stamp_conductance("com", "nc", 1e-11 if energized else 1e4)
