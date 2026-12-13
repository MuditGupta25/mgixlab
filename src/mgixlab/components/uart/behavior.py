def eval_uart(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    v_3v3 = gnd + min(3.3, max(vcc - gnd, 0.0))
    state.drive_analog("3v3", v_3v3, r_out=1.0)
    # UART TX idles HIGH at logic level (3.3V)
    tx_level = state.memory.get("tx_level", v_3v3)
    state.drive_digital("tx", tx_level, r_out=35.0)
    rx_hi = state.node_voltage("rx", default=v_3v3) >= (gnd + 1.5)
    state.memory["rx_high"] = rx_hi
