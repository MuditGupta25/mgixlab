def stamp_battery_9v(ctx, comp, nodes):
    v = float(comp.parameters.get("voltage", 9.0))
    r_int = max(float(comp.parameters.get("internal_resistance", 1.5)), 1e-6)
    ctx.stamp_voltage_source(comp.id, nodes.get("positive"), nodes.get("negative"), v, r_series=r_int)
