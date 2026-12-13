def _step_ff(state, prefix, d_pin, clk_pin, pre_pin, clr_pin, q_pin, qn_pin, vcc, gnd):
    v_th = gnd + 0.5 * (vcc - gnd)
    is_high = lambda p, default: state.node_voltage(p, default=default) >= v_th
    pre_n = is_high(pre_pin, vcc)
    clr_n = is_high(clr_pin, vcc)
    clk = is_high(clk_pin, gnd)
    prev_clk = bool(state.memory.get(f"{prefix}_prev_clk", False))
    q = bool(state.memory.get(f"{prefix}_q", False))

    if not pre_n and not clr_n:
        q = True
    elif not pre_n:
        q = True
    elif not clr_n:
        q = False
    elif clk and not prev_clk:
        q = is_high(d_pin, gnd)

    state.memory[f"{prefix}_prev_clk"] = clk
    state.memory[f"{prefix}_q"] = q
    state.drive_digital(q_pin, vcc if q else gnd, r_out=25.0)
    state.drive_digital(qn_pin, gnd if q else vcc, r_out=25.0)


def eval_d_flipflop(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    _step_ff(state, "ff1", "d", "clk", "pre1", "clr1", "q", "q_bar", vcc, gnd)
    _step_ff(state, "ff2", "d2", "clk2", "pre2", "clr2", "q2", "q2_bar", vcc, gnd)
