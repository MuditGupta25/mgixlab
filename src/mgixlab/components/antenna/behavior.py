def stamp_antenna(ctx, comp, nodes):
    z0 = max(float(comp.parameters.get("impedance", 50.0)), 1e-3)
    vrx = float(comp.parameters.get("rx_voltage", 0.0))
    ns = nodes.get("signal") or nodes.get("feed")
    ng = nodes.get("gnd") or nodes.get("ground")
    ctx.stamp_voltage_source(comp.id, ns, ng, vrx, r_series=z0)
