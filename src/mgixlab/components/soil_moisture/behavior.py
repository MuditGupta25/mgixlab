def eval_soil_moisture(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    m = min(max(float(comp.parameters.get("moisture", 0.4)), 0.0), 1.0)
    thresh = float(comp.parameters.get("threshold", 0.5))
    # Wet soil conducts more, pulling analog output closer to GND
    v_out = gnd + (1.0 - 0.85 * m) * (vcc - gnd)
    state.drive_analog("out", v_out, r_out=1000.0)
    state.drive_digital("do", gnd if m >= thresh else vcc, r_out=50.0)
