def eval_component(comp, state):
    rating = float((comp.parameters or {}).get("rating_a", 1.0))
    va = state.node_voltage("a", default=0.0)
    vb = state.node_voltage("b", default=0.0)
    r_on = 0.05
    current = abs(va - vb) / r_on
    blown = bool(state.memory.get("blown", False)) or current > rating
    state.memory["blown"] = blown
    state.stamp_conductance("a", "b", 1e-9 if blown else (1.0 / r_on))
