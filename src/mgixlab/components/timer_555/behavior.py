def eval_timer_555(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    span = max(vcc - gnd, 0.0)
    # Internal 5k-5k-5k voltage divider connected to ctrl pin
    n_mid = state.internal_node("div_mid")
    state.stamp_conductance("vcc", "ctrl", 1.0 / 5000.0)
    state.stamp_conductance("ctrl", n_mid, 1.0 / 5000.0)
    state.stamp_conductance(n_mid, "gnd", 1.0 / 5000.0)

    v_ctrl = state.node_voltage("ctrl", default=gnd + (2.0 / 3.0) * span)
    v_lower = gnd + 0.5 * (v_ctrl - gnd)
    v_trig = state.node_voltage("trig", default=vcc)
    v_thresh = state.node_voltage("thresh", default=gnd)
    v_reset = state.node_voltage("reset", default=vcc)

    q = bool(state.memory.get("q", False))
    if (v_reset - gnd) < 0.7:
        q = False
    elif v_trig < v_lower:
        q = True
    elif v_thresh > v_ctrl:
        q = False
    state.memory["q"] = q

    v_out = (vcc - 1.2) if (q and span > 2.0) else (gnd + 0.1)
    state.drive_digital("out", max(gnd, v_out), r_out=15.0)
    # Discharge transistor conducts to GND when Q is low
    state.stamp_conductance("disch", "gnd", 1e-10 if q else 1.0 / 10.0)
