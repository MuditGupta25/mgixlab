def eval_temp_sensor(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    temp_c = float(comp.parameters.get("temperature_c", 25.0))
    # TMP36 curve: 500 mV offset at 0 C + 10 mV/C
    v_out = min(vcc, max(gnd, gnd + 0.5 + 0.01 * temp_c))
    state.drive_analog("out", v_out, r_out=50.0)
