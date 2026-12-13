def stamp_resistor(ctx, comp, nodes):
    r = max(float(comp.parameters.get("resistance", 1000.0)), 1e-12)
    n1 = nodes.get("1") or nodes.get("a")
    n2 = nodes.get("2") or nodes.get("b")
    ctx.stamp_conductance(n1, n2, 1.0 / r)
