def eval_adc(ctx, comp, state):
    vdd = state.node_voltage("vdd", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    vref = max(float(comp.parameters.get("vref", vdd - gnd)), 1e-3)
    bits = int(comp.parameters.get("bits", 12))
    max_code = (1 << bits) - 1
    channels = {}
    for ch, pin in [("a0", "vin"), ("a1", "a1"), ("a2", "a2"), ("a3", "a3")]:
        vin = state.node_voltage(pin, default=gnd)
        norm = min(max((vin - gnd) / vref, 0.0), 1.0)
        channels[ch] = int(round(norm * max_code))
    state.memory["adc_codes"] = channels
    thresh = float(comp.parameters.get("threshold", 0.5 * vref))
    v0 = state.node_voltage("vin", default=gnd) - gnd
    alert = v0 >= thresh
    state.drive_digital("alrt", vdd if alert else gnd, r_out=50.0)
    state.drive_digital("dout", vdd if (channels["a0"] & 1) else gnd, r_out=50.0)
    state.drive_digital("digital_out", vdd if alert else gnd, r_out=50.0)
