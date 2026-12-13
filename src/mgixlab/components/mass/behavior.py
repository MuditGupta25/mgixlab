def stamp_mass(ctx, comp, nodes):
    m = max(float(comp.parameters.get("mass", 1.0)), 1e-9)
    na = nodes.get("a") or nodes.get("mechanical")
    nb = nodes.get("b") or ctx.ground_node("mechanical")
    ctx.stamp_capacitor(na, nb, m, comp.initial_state.get("velocity", 0.0))
