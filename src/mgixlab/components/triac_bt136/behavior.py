def eval_component(comp, state):
    vg = state.node_voltage("gate", default=0.0)
    vm1 = state.node_voltage("mt1", default=0.0)
    on = abs(vg - vm1) >= 1.0
    state.stamp_conductance("gate", "mt1", 0.01 if on else 1e-8)
    state.stamp_conductance("mt2", "mt1", 5.0 if on else 1e-8)
