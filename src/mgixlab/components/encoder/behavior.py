def eval_encoder(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    rpm = float(comp.parameters.get("rpm", 60.0))
    ppr = max(float(comp.parameters.get("ppr", 20.0)), 1.0)
    freq = abs(rpm / 60.0) * ppr
    phase = (state.time * freq) % 1.0
    if rpm < 0:
        phase = (1.0 - phase) % 1.0
    a_high = phase < 0.5
    b_high = ((phase - 0.25) % 1.0) < 0.5
    state.drive_digital("clk", vcc if a_high else gnd, r_out=50.0)
    state.drive_digital("dt", vcc if b_high else gnd, r_out=50.0)
    pressed = bool(comp.parameters.get("pressed", False))
    state.stamp_conductance("sw", "gnd", 1e3 if pressed else 1e-9)
