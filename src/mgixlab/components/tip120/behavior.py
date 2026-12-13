def eval_component(comp, state):
    vb = state.node_voltage("base", default=0.0)
    ve = state.node_voltage("emitter", default=0.0)
    on = (vb - ve) >= 1.2
    state.stamp_conductance("base", "emitter", 0.002 if on else 1e-8)
    state.stamp_conductance("collector", "emitter", 2.0 if on else 1e-8)
