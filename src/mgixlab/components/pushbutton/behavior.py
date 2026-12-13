def stamp_pushbutton(ctx, comp, nodes):
    pressed = bool(comp.parameters.get("pressed", comp.initial_state.get("pressed", False)))
    ctx.stamp_conductance(nodes.get("a"), nodes.get("a2"), 1e9)
    ctx.stamp_conductance(nodes.get("b"), nodes.get("b2"), 1e9)
    r_sw = 1e-3 if pressed else 1e12
    ctx.stamp_conductance(nodes.get("a"), nodes.get("b"), 1.0 / r_sw)
