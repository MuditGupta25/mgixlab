def stamp_force_source(ctx, comp, nodes):
    f = float(comp.parameters.get("force", 1.0))
    ctx.stamp_current_source(nodes.get("a"), nodes.get("b"), f)
