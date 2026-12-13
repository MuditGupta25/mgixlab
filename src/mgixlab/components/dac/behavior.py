def eval_dac(ctx, comp, state):
    state.stamp_conductance("gnd", "gnd2", 1e9)
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    bits = int(comp.parameters.get("bits", 12))
    max_code = max((1 << bits) - 1, 1)
    if "digital_in" in state.connected_ports:
        din = state.node_voltage("digital_in", default=gnd)
        frac = min(max((din - gnd) / max(vcc - gnd, 1e-3), 0.0), 1.0)
    else:
        code = int(state.memory.get("dac_code", comp.parameters.get("code", 2048)))
        frac = min(max(code / max_code, 0.0), 1.0)
    v_out = gnd + frac * (vcc - gnd)
    state.drive_analog("vout", v_out, r_out=1.0)
