def eval_component(comp, state):
    params = comp.parameters or {}
    r_tot = max(float(params.get("resistance", 10000.0)), 1.0)
    pos = max(0.0, min(1.0, float(params.get("position", 0.5))))
    r1 = max(1.0, r_tot * pos)
    r2 = max(1.0, r_tot * (1.0 - pos))
    state.stamp_conductance("1", "2", 1.0 / r1)
    state.stamp_conductance("2", "3", 1.0 / r2)
