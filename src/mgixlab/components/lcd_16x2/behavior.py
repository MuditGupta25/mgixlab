def eval_lcd_16x2(ctx, comp, state):
    vcc = state.node_voltage("vcc", default=5.0)
    gnd = state.node_voltage("gnd", default=0.0)
    v_th = gnd + 0.5 * (vcc - gnd)

    # Backlight LED diode/resistor path between led_a and led_k
    va = state.node_voltage("led_a", default=gnd)
    vk = state.node_voltage("led_k", default=gnd)
    state.stamp_conductance("led_a", "led_k", (1.0 / 100.0) if (va - vk) > 2.8 else 1e-9)

    # Contrast bias input
    state.stamp_conductance("vo", "gnd", 1.0 / 10000.0)

    is_hi = lambda pin: state.node_voltage(pin, default=gnd) >= v_th
    en = is_hi("en")
    prev_en = bool(state.memory.get("prev_en", False))
    rs = is_hi("rs")
    rw = is_hi("rw")

    ddram = state.memory.setdefault("ddram", [" "] * 32)
    cursor = int(state.memory.get("cursor", 0))
    four_bit = bool(state.memory.get("four_bit", False))

    # Latch 8-bit or 4-bit nibble on falling edge of EN
    if prev_en and not en and not rw:
        bus = 0
        for bit in range(8):
            if is_hi(f"d{bit}"):
                bus |= (1 << bit)

        if four_bit:
            nibble = (bus >> 4) & 0x0F
            high_nibble = state.memory.get("pending_nibble")
            if high_nibble is None:
                state.memory["pending_nibble"] = nibble
                bus = None
            else:
                bus = (high_nibble << 4) | nibble
                state.memory["pending_nibble"] = None

        if bus is not None:
            if not rs:
                if bus == 0x01:
                    ddram[:] = [" "] * 32
                    cursor = 0
                elif bus == 0x02:
                    cursor = 0
                elif (bus & 0xF0) == 0x20:
                    four_bit = (bus & 0x10) == 0
                    state.memory["four_bit"] = four_bit
                elif bus & 0x80:
                    addr = bus & 0x7F
                    cursor = (addr - 0x40 + 16) if addr >= 0x40 else addr
            else:
                if 0 <= cursor < 32:
                    ddram[cursor] = chr(bus) if 32 <= bus <= 126 else "?"
                    cursor = (cursor + 1) % 32

    state.memory["prev_en"] = en
    state.memory["cursor"] = cursor
    state.memory["display_lines"] = ["".join(ddram[:16]), "".join(ddram[16:32])]
