def eval_component(comp, state):
    params = comp.parameters or {}
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    x_pos = min(max(float(params.get("x", 0.5)), 0.0), 1.0)
    y_pos = min(max(float(params.get("y", 0.5)), 0.0), 1.0)
    pressed = int(round(float(params.get("pressed", 0))))
    state.drive_analog("vrx", gnd + (vcc - gnd) * x_pos, r_out=500.0)
    state.drive_analog("vry", gnd + (vcc - gnd) * y_pos, r_out=500.0)
    state.stamp_conductance("sw", "gnd", 100.0 if pressed else 1e-8)
