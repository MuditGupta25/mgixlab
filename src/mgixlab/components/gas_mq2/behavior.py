def eval_gas_mq2(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    state.stamp_conductance("vcc", "gnd", 1.0 / 33.0)  # Heater coil load
    ppm = max(float(comp.parameters.get("ppm", 100.0)), 0.0)
    thresh = float(comp.parameters.get("threshold_ppm", 300.0))
    frac = min(ppm / 1000.0, 1.0)
    v_ao = gnd + (0.1 + 0.85 * frac) * (vcc - gnd)
    state.drive_analog("ao", v_ao, r_out=1000.0)
    state.drive_digital("do", gnd if ppm >= thresh else vcc, r_out=50.0)
