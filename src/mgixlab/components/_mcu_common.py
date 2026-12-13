def _tie_rails(state, pins):
    valid = [p for p in pins if p]
    for p in valid[1:]:
        state.stamp_conductance(valid[0], p, 1e9)


def _eval_mcu_core(comp, state, *, gnd_pins, vcc_pin, rail_5v_pins=(), rail_3v3_pins=(), reset_pin=None, v_logic=3.3):
    _tie_rails(state, gnd_pins)
    if rail_5v_pins:
        _tie_rails(state, rail_5v_pins)
    if rail_3v3_pins:
        _tie_rails(state, rail_3v3_pins)

    gnd = state.node_voltage(gnd_pins[0], default=0.0)
    v5_candidates = [state.node_voltage(p, default=0.0) for p in rail_5v_pins if p]
    vin = max(v5_candidates + [state.node_voltage("vin", default=state.node_voltage("vbus", default=0.0))])
    v_main = state.node_voltage(vcc_pin, default=0.0)
    if (v_main - gnd) < 1.8 and (vin - gnd) >= 4.5:
        v_main = gnd + v_logic
        state.drive_analog(vcc_pin, v_main, r_out=0.5)

    if rail_3v3_pins and vcc_pin != rail_3v3_pins[0] and (v_main - gnd) >= 3.6:
        state.drive_analog(rail_3v3_pins[0], gnd + 3.3, r_out=0.5)

    in_reset = False
    if reset_pin:
        v_rst = state.node_voltage(reset_pin, default=v_main)
        in_reset = (v_rst - gnd) < 0.3 * max(v_main - gnd, 1.0)

    powered = (v_main - gnd) >= 1.8 and not in_reset
    state.memory["powered"] = powered
    state.memory["in_reset"] = in_reset
    state.memory["v_logic"] = max(v_main - gnd, 0.0) if powered else 0.0
    return powered, gnd, v_main
