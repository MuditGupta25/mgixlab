def eval_component(comp, state):
    vcc = state.node_voltage("vcc", default=0.0)
    gnd = state.node_voltage("gnd", default=0.0)
    state.stamp_conductance("vcc", "gnd", 0.001)
    if (vcc - gnd) >= 2.6:
        state.drive_analog("e_plus", vcc, r_out=10.0)
        state.drive_analog("e_minus", gnd, r_out=10.0)
        state.drive_digital("dt", False, v_high=vcc, v_low=gnd)
