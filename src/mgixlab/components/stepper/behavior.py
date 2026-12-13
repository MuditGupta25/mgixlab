def stamp_stepper(ctx, comp, nodes):
    r = max(float(comp.parameters.get("coil_resistance", 4.0)), 1e-3)
    l = max(float(comp.parameters.get("coil_inductance", 3e-3)), 1e-9)
    na_int = ctx.internal_node(comp.id, "coil_a")
    nb_int = ctx.internal_node(comp.id, "coil_b")
    ctx.stamp_conductance(nodes.get("a1"), na_int, 1.0 / r)
    ctx.stamp_inductor(f"{comp.id}_a", na_int, nodes.get("a2"), l, 0.0)
    ctx.stamp_conductance(nodes.get("b1"), nb_int, 1.0 / r)
    ctx.stamp_inductor(f"{comp.id}_b", nb_int, nodes.get("b2"), l, 0.0)
