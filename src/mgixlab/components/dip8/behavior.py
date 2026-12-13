def eval_dip8(ctx, comp, state):
    r_iso = max(float(comp.parameters.get("pin_resistance", 1e9)), 1.0)
    for i in range(1, 9):
        state.stamp_conductance(f"p{i}", "p4", 1.0 / r_iso)
