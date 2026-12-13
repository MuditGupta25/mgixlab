def eval_component(comp, state):
    params = comp.parameters or {}
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    magnet = int(round(float(params.get("magnet", 0))))
    state.stamp_conductance("vcc", "gnd", 0.001)
    if (vcc - gnd) >= 3.8 and magnet:
        state.stamp_conductance("out", "gnd", 10.0)
    else:
        state.stamp_conductance("out", "gnd", 1e-8)
