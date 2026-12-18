def eval_component(comp, state):
    params = comp.parameters or {}
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    touched = int(round(float(params.get("touched", params.get("pressed", 0)))))
    state.stamp_conductance("vcc", "gnd", 1e-5)
    if (vcc - gnd) >= 2.0 and touched:
        state.stamp_conductance("out", "vcc", 0.01)
    else:
        state.stamp_conductance("out", "gnd", 0.01)
