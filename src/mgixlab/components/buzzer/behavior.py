def stamp_buzzer(ctx, comp, nodes):
    r = max(float(comp.parameters.get("resistance", 42.0)), 1.0)
    np = nodes.get("positive") or nodes.get("a")
    nn = nodes.get("negative") or nodes.get("b")
    ctx.stamp_conductance(np, nn, 1.0 / r)
