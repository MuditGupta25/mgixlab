def eval_servo(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    state.stamp_conductance("vcc", "gnd", 1.0 / 50.0)
    state.stamp_conductance("signal", "gnd", 1.0 / 10000.0)
    v_th = gnd + 0.5 * (vcc - gnd)
    sig = state.node_voltage("signal", default=gnd) >= v_th
    prev_sig = bool(state.memory.get("prev_sig", False))
    if sig and not prev_sig:
        state.memory["pulse_start"] = state.time
    elif not sig and prev_sig and "pulse_start" in state.memory:
        pw_us = (state.time - float(state.memory["pulse_start"])) * 1e6
        angle = min(max((pw_us - 1000.0) * 180.0 / 1000.0, 0.0), 180.0)
        state.memory["angle"] = angle
    state.memory["prev_sig"] = sig
    state.memory.setdefault("angle", float(comp.parameters.get("initial_angle", 90.0)))
