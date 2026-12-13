def eval_clock_source(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    en_v = state.node_voltage("en", default=vcc)
    enabled = (en_v - gnd) >= 0.4 * (vcc - gnd)
    freq = float(comp.parameters.get("frequency", 1000.0))
    duty = float(comp.parameters.get("duty_cycle", 0.5))
    phase = (state.time * freq) % 1.0
    high = enabled and (phase < duty)
    state.drive_digital("out", vcc if high else gnd, r_out=25.0)
