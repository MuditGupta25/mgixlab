def eval_component(comp, state):
    params = comp.parameters or {}
    r_tot = max(float(params.get("resistance", 10000.0)), 1.0)
    pos = min(max(float(params.get("position", 0.5)), 0.001), 0.999)
    state.stamp_conductance("1", "2", 1.0 / (r_tot * pos))
    state.stamp_conductance("2", "3", 1.0 / (r_tot * (1.0 - pos)))
