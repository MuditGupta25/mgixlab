def eval_component(comp, state):
    closed = int(round(float((comp.parameters or {}).get("closed", 0))))
    state.stamp_conductance("a", "b", 100.0 if closed else 1e-9)
