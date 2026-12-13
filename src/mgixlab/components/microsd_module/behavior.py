def eval_component(comp, state):
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    state.stamp_conductance("vcc", "gnd", 0.002)
    state.memory["powered"] = (vcc - gnd) >= 2.7
