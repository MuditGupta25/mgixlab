def eval_component(comp, state):
    params = comp.parameters or {}
    pressed = int(round(float(params.get("pressed", 0))))
    state.stamp_conductance("com", "no", 20.0 if pressed else 1e-8)
    state.stamp_conductance("com", "nc", 1e-8 if pressed else 20.0)
