def stamp_dc_supply(ctx, comp, nodes):
    v = float(comp.parameters.get("voltage", 5.0))
    r_int = max(float(comp.parameters.get("internal_resistance", 1e-6)), 1e-9)
    np = nodes.get("positive") or nodes.get("vcc")
    nn = nodes.get("negative") or nodes.get("gnd")
    ctx.stamp_voltage_source(comp.id, np, nn, v, r_series=r_int)
