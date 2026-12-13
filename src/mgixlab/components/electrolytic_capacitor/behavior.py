def stamp_electrolytic_capacitor(ctx, comp, nodes):
    c = max(float(comp.parameters.get("capacitance", 10e-6)), 1e-15)
    esr = max(float(comp.parameters.get("esr", 0.05)), 1e-6)
    np = nodes.get("positive") or nodes.get("a") or nodes.get("1")
    nn = nodes.get("negative") or nodes.get("b") or nodes.get("2")
    n_int = ctx.internal_node(comp.id, "esr")
    ctx.stamp_conductance(np, n_int, 1.0 / esr)
    ctx.stamp_capacitor(n_int, nn, c, comp.initial_state.get("voltage", 0.0))
