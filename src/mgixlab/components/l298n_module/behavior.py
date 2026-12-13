def _drive_half_bridge(state, out_pin, en, logic_hi, vms, gnd, v_drop, r_on):
    if not en:
        state.stamp_conductance(out_pin, "gnd", 1e-9)
        return
    target = max(gnd, vms - v_drop) if logic_hi else (gnd + 0.2)
    state.drive_analog(out_pin, target, r_out=r_on)


def eval_l298n(ctx, comp, state):
    vms = state.node_voltage("vms", default=12.0)
    gnd = state.node_voltage("gnd", default=0.0)
    v5 = state.node_voltage("5v", default=5.0)
    v_th = gnd + 0.4 * max(v5 - gnd, 3.3)
    v_drop = float(comp.parameters.get("saturation_drop", 1.4))
    r_on = max(float(comp.parameters.get("on_resistance", 0.6)), 1e-3)

    is_hi = lambda pin: state.node_voltage(pin, default=gnd) >= v_th
    ena = is_hi("ena")
    enb = is_hi("enb")

    _drive_half_bridge(state, "out1", ena, is_hi("in1"), vms, gnd, v_drop, r_on)
    _drive_half_bridge(state, "out2", ena, is_hi("in2"), vms, gnd, v_drop, r_on)
    _drive_half_bridge(state, "out3", enb, is_hi("in3"), vms, gnd, v_drop, r_on)
    _drive_half_bridge(state, "out4", enb, is_hi("in4"), vms, gnd, v_drop, r_on)
