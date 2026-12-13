def eval_component(comp, state):
    vf = 0.7
    vac1 = state.node_voltage("ac1", default=0.0)
    vac2 = state.node_voltage("ac2", default=0.0)
    vp = state.node_voltage("plus", default=0.0)
    vm = state.node_voltage("minus", default=0.0)
    for ac_pin in ("ac1", "ac2"):
        vac = vac1 if ac_pin == "ac1" else vac2
        state.stamp_conductance(ac_pin, "plus", 0.5 if (vac - vp) >= vf else 1e-8)
        state.stamp_conductance("minus", ac_pin, 0.5 if (vm - vac) >= vf else 1e-8)
