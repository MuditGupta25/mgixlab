def eval_logic_gate(ctx, comp, state):
    vcc = float(comp.parameters.get("vcc", 5.0))
    v_th = 0.5 * vcc
    a = state.node_voltage("a", default=0.0) >= v_th
    b = state.node_voltage("b", default=0.0) >= v_th
    gtype = str(comp.parameters.get("gate_type", "AND")).upper()
    ops = {
        "AND": a and b,
        "NAND": not (a and b),
        "OR": a or b,
        "NOR": not (a or b),
        "XOR": a ^ b,
        "XNOR": not (a ^ b),
        "NOT": not a,
        "BUF": a,
    }
    out = ops.get(gtype, a and b)
    state.drive_digital("y", vcc if out else 0.0, r_out=25.0)
