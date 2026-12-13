def eval_component(comp, state):
    c = float((comp.parameters or {}).get("capacitance", 10e-6))
    dt = max(float(getattr(state, "dt", 1e-3)), 1e-6)
    g = min(c / dt, 10.0)
    state.stamp_conductance("positive", "negative", max(g, 1e-7))
