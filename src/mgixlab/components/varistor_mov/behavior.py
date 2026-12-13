def eval_component(comp, state):
    vclamp = float((comp.parameters or {}).get("clamping_voltage", 18.0))
    va = state.node_voltage("a", default=0.0)
    vb = state.node_voltage("b", default=0.0)
    state.stamp_conductance("a", "b", 1.0 if abs(va - vb) >= vclamp else 1e-8)
