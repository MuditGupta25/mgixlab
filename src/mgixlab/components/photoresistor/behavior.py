def stamp_photoresistor(ctx, comp, nodes):
    lux = max(float(comp.parameters.get("lux", 500.0)), 1e-3)
    r_dark = float(comp.parameters.get("r_dark", 1e6))
    r_10 = float(comp.parameters.get("r_10lux", 10000.0))
    gamma = float(comp.parameters.get("gamma", 0.7))
    r = min(r_dark, max(50.0, r_10 * ((10.0 / lux) ** gamma)))
    n1 = nodes.get("1") or nodes.get("a")
    n2 = nodes.get("2") or nodes.get("b")
    ctx.stamp_conductance(n1, n2, 1.0 / r)
