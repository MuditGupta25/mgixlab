import math


def stamp_thermistor(ctx, comp, nodes):
    t_c = float(comp.parameters.get("temperature_c", 25.0))
    r25 = float(comp.parameters.get("r25", 10000.0))
    beta = float(comp.parameters.get("beta", 3950.0))
    t_k = max(t_c + 273.15, 1.0)
    r = max(1.0, r25 * math.exp(beta * ((1.0 / t_k) - (1.0 / 298.15))))
    n1 = nodes.get("1") or nodes.get("a")
    n2 = nodes.get("2") or nodes.get("b")
    ctx.stamp_conductance(n1, n2, 1.0 / r)
