def stamp_flex(ctx, comp, nodes):
    angle = min(max(float(comp.parameters.get("bend_angle", 0.0)), 0.0), 180.0)
    r_flat = float(comp.parameters.get("r_flat", 25000.0))
    r_bent = float(comp.parameters.get("r_bent", 100000.0))
    r = max(1.0, r_flat + (angle / 90.0) * (r_bent - r_flat))
    n1 = nodes.get("1") or nodes.get("p1")
    n2 = nodes.get("2") or nodes.get("p2")
    ctx.stamp_conductance(n1, n2, 1.0 / r)
