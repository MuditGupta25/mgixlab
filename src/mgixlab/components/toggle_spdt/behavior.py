def eval_component(comp, state):
    pos = int(round(float((comp.parameters or {}).get("position", 0))))
    if pos == 0:
        state.stamp_conductance("common", "a", 100.0)
        state.stamp_conductance("common", "b", 1e-9)
    else:
        state.stamp_conductance("common", "b", 100.0)
        state.stamp_conductance("common", "a", 1e-9)
