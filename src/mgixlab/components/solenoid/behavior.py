def stamp_solenoid(ctx, comp, nodes):
    r = max(float(comp.parameters.get("resistance", 12.0)), 1e-3)
    l = max(float(comp.parameters.get("inductance", 15e-3)), 1e-9)
    np = nodes.get("positive") or nodes.get("p1")
    nn = nodes.get("negative") or nodes.get("p2")
    n_int = ctx.internal_node(comp.id, "coil")
    ctx.stamp_conductance(np, n_int, 1.0 / r)
    ctx.stamp_inductor(comp.id, n_int, nn, l, comp.initial_state.get("current", 0.0))
