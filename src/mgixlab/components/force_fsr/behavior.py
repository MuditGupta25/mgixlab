def stamp_fsr(ctx, comp, nodes):
    force = max(float(comp.parameters.get("force_n", 0.0)), 0.0)
    r_open = float(comp.parameters.get("r_no_load", 1e7))
    r = r_open if force <= 1e-4 else max(200.0, 10000.0 / force)
    n1 = nodes.get("1") or nodes.get("p1")
    n2 = nodes.get("2") or nodes.get("p2")
    ctx.stamp_conductance(n1, n2, 1.0 / r)
