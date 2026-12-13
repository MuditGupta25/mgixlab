def stamp_ammeter(ctx, comp, nodes):
    np = nodes.get("positive") or nodes.get("a")
    nn = nodes.get("negative") or nodes.get("b")
    r_shunt = max(float(comp.parameters.get("shunt_resistance", 1e-6)), 1e-9)
    ctx.stamp_voltage_source(comp.id, np, nn, 0.0, r_series=r_shunt)
