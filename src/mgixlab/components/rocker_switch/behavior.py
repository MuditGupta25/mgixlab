def eval_component(comp, state):
    params = comp.parameters or {}
    closed = bool(params.get("closed", float(params.get("position", 0)) > 0.5))
    state.stamp_conductance("a", "b", 20.0 if closed else 1e-8)
