def eval_distance_sensor(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    v_th = gnd + 0.5 * (vcc - gnd)
    dist_cm = min(max(float(comp.parameters.get("distance_cm", 50.0)), 2.0), 400.0)
    trig = state.node_voltage("trig", default=gnd) >= v_th
    prev_trig = bool(state.memory.get("prev_trig", False))
    if prev_trig and not trig:
        # Echo pulse duration: ~58 us per cm
        state.memory["echo_until"] = state.time + dist_cm * 58e-6
    state.memory["prev_trig"] = trig
    echo_high = state.time < float(state.memory.get("echo_until", -1.0))
    state.drive_digital("echo", vcc if echo_high else gnd, r_out=25.0)
    state.drive_analog("out", gnd + (dist_cm / 400.0) * (vcc - gnd), r_out=100.0)
