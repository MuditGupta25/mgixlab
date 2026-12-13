def stamp_potentiometer(ctx, comp, nodes):
    r_tot = max(float(comp.parameters.get("resistance", 10000.0)), 1e-6)
    alpha = min(max(float(comp.parameters.get("position", 0.5)), 1e-6), 1.0 - 1e-6)
    n1 = nodes.get("1") or nodes.get("a")
    nw = nodes.get("2") or nodes.get("wiper")
    n3 = nodes.get("3") or nodes.get("b")
    ctx.stamp_conductance(n1, nw, 1.0 / (r_tot * alpha))
    ctx.stamp_conductance(nw, n3, 1.0 / (r_tot * (1.0 - alpha)))
