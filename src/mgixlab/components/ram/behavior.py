def eval_ram(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    v_th = gnd + 0.5 * (vcc - gnd)
    is_high = lambda p, default=True: state.node_voltage(p, default=(vcc if default else gnd)) >= v_th

    cs_active = not is_high("cs", True)
    we_active = not is_high("we", True)
    oe_active = not is_high("oe", True)

    addr_pins = ["addr"] + [f"a{i}" for i in range(1, 15)]
    addr = 0
    for bit, pin in enumerate(addr_pins):
        if is_high(pin, False):
            addr |= (1 << bit)

    io_pins = ["data"] + [f"io{i}" for i in range(1, 8)]
    mem = state.memory.setdefault("sram", {})

    if cs_active and we_active:
        val = 0
        for bit, pin in enumerate(io_pins):
            if is_high(pin, False):
                val |= (1 << bit)
        mem[addr] = val
    elif cs_active and oe_active:
        val = int(mem.get(addr, 0))
        for bit, pin in enumerate(io_pins):
            state.drive_digital(pin, vcc if ((val >> bit) & 1) else gnd, r_out=35.0)
