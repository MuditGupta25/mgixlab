import math
from mgixlab.ir.analog import AnalogElement, AnalogNode


def _tanh_step(expr: str, thresh: float = 2.0, slope: float = 20.0) -> str:
    return f"(0.5*(1+tanh({slope}*(({expr})-({thresh})))))"


def _smooth_max0(expr: str, eps: float = 0.01) -> str:
    return f"(0.5*(({expr})+sqrt((({expr}))*(({expr}))+{eps})))"


def _smooth_min(a: str, b: str, eps: float = 0.0025) -> str:
    return f"(0.5*(({a})+({b})-sqrt((({a})-({b}))*(({a})-({b}))+{eps})))"


def _smooth_clamp(expr: str, lo: str, hi: str) -> str:
    if lo in {"0", "V(0)"}:
        h = f"(0.5*sqrt(({hi})*({hi})+1e-4))"
        return f"({h}*(1+tanh((({expr})-{h})/{h})))"
    mid = f"(0.5*(({hi})+({lo})))"
    span = f"(0.5*sqrt((({hi})-({lo}))*(({hi})-({lo}))+1e-4))"
    return f"({mid}+{span}*tanh((({expr})-{mid})/{span}))"


def get_internal_union_groups(model_id: str) -> list[list[str]]:
    from mgixlab.components._solver_bridge import normalize_solver_model_id
    model_id = normalize_solver_model_id(model_id)
    if model_id == "ic.l293d":
        return [["gnd1", "gnd2", "gnd3", "gnd4"]]
    if model_id == "ic.mcp3008":
        return [["dgnd", "agnd"]]
    return []


def compile_behavioral_ic(
    component,
    model,
    values: dict,
    port_nodes: dict[str, str],
    wired_ports: set[tuple[str, str]],
    elements: list[AnalogElement],
    extra_nodes: list[AnalogNode],
    analysis_type: str = "dc_operating_point",
    initial_voltages: dict | None = None,
    window_start_time: float = 0.0,
) -> bool:
    from mgixlab.components._solver_bridge import normalize_solver_model_id, expand_port_aliases
    cid = component.id
    mid = normalize_solver_model_id(model.id)
    port_nodes = expand_port_aliases(mid, dict(port_nodes))
    for _pa, _pb in (
        ("gnd", "ground"),
        ("gnd", "vss"),
        ("trig", "trigger"),
        ("out", "output"),
        ("ctrl", "control"),
        ("thresh", "threshold"),
        ("disch", "discharge"),
        ("vcc", "supply"),
        ("vcc", "vdd"),
        ("vo", "v0"),
        ("vo", "vee"),
        ("vo", "contrast"),
        ("led_a", "led+"),
        ("led_a", "leda"),
        ("led_a", "bla"),
        ("led_k", "led-"),
        ("led_k", "ledk"),
        ("led_k", "blk"),
        ("ao", "aout"),
        ("do", "dout"),
    ):
        if _pa in port_nodes and _pb not in port_nodes:
            port_nodes[_pb] = port_nodes[_pa]
        elif _pb in port_nodes and _pa not in port_nodes:
            port_nodes[_pa] = port_nodes[_pb]

    def node(port_id: str, fallback: str = "0") -> str:
        return port_nodes.get(port_id, fallback)

    def vdiff(n_a: str, n_b: str) -> str:
        if n_a == n_b:
            return "0.0"
        if n_b == "0":
            return f"V({n_a})"
        if n_a == "0":
            return f"(-V({n_b}))"
        return f"(V({n_a})-V({n_b}))"

    from mgixlab.components._solver_bridge import get_port_alias_groups
    _alias_groups = get_port_alias_groups(mid, list(port_nodes.keys()))

    _syn_pairs = (
        ("gnd", "ground"),
        ("trig", "trigger"),
        ("out", "output"),
        ("ctrl", "control"),
        ("thresh", "threshold"),
        ("disch", "discharge"),
        ("vcc", "supply"),
        ("ao", "aout"),
        ("do", "dout"),
    )

    def is_wired(port_id: str) -> bool:
        if (cid, port_id) in wired_ports:
            return True
        for a, b in _syn_pairs:
            if port_id == a and (cid, b) in wired_ports:
                return True
            if port_id == b and (cid, a) in wired_ports:
                return True
        for grp in _alias_groups:
            if port_id in grp and any((cid, alias) in wired_ports for alias in grp):
                return True
        return False

    def add_node(suffix: str) -> str:
        nid = f"n_{cid}_{suffix}"
        extra_nodes.append(AnalogNode(id=nid, reference=False))
        return nid

    def add_res(suffix: str, n1: str, n2: str, r: float):
        if n1 == n2:
            return
        elements.append(AnalogElement(
            instance_id=f"R_{cid}_{suffix}",
            model_id=mid,
            element_type="R",
            positive_node=n1,
            negative_node=n2,
            nodes=[n1, n2],
            parameters={"resistance": r},
        ))

    def add_cap(suffix: str, n1: str, n2: str, c: float):
        if n1 == n2:
            return
        elements.append(AnalogElement(
            instance_id=f"C_{cid}_{suffix}",
            model_id=mid,
            element_type="C",
            positive_node=n1,
            negative_node=n2,
            nodes=[n1, n2],
            parameters={"capacitance": c},
        ))

    def add_bv(suffix: str, n_pos: str, n_neg: str, expr: str):
        if n_pos == n_neg:
            return
        elements.append(AnalogElement(
            instance_id=f"B_{cid}_{suffix}",
            model_id=mid,
            element_type="B",
            positive_node=n_pos,
            negative_node=n_neg,
            nodes=[n_pos, n_neg],
            parameters={"source_kind": "V", "expression": expr},
        ))

    def add_bi(suffix: str, n_pos: str, n_neg: str, expr: str):
        if n_pos == n_neg:
            return
        elements.append(AnalogElement(
            instance_id=f"B_{cid}_{suffix}",
            model_id=mid,
            element_type="B",
            positive_node=n_pos,
            negative_node=n_neg,
            nodes=[n_pos, n_neg],
            parameters={"source_kind": "I", "expression": expr},
        ))

    def drive_pin_voltage(suffix: str, target_pin: str, ref_node: str, v_expr: str, r_out: float = 10.0):
        ext = node(target_pin)
        if ext == ref_node:
            return
        int_n = add_node(f"{suffix}_int")
        add_bv(f"{suffix}_src", int_n, ref_node, v_expr)
        add_res(f"{suffix}_rout", int_n, ext, r_out)

    def add_raw(suffix: str, spice_line: str):
        elements.append(AnalogElement(
            instance_id=f"B_{cid}_raw_{suffix}",
            model_id=mid,
            element_type="B",
            positive_node="0",
            negative_node="0",
            nodes=["0", "0"],
            parameters={"expression": "0", "spice_line": spice_line},
        ))

    for _idx, _pn in enumerate(sorted(set(port_nodes.values()))):
        if _pn and _pn != "0":
            add_res(f"pinref_{_idx}", _pn, "0", 1e9)

    # -----------------------------------------------------------------------
    # 0. Extended Sensors, Modules, Power & Discrete Switches (30-Part Expansion)
    # -----------------------------------------------------------------------
    if mid == "sensor.hall_a3144":
        vcc = node("vcc")
        gnd = node("gnd")
        out = node("out")
        add_res("iq", vcc, gnd, 1000.0)
        magnet = 1.0 if int(round(float(values.get("magnet", 0)))) else 0.0
        if magnet > 0.5:
            pwr_on = _tanh_step(vdiff(vcc, gnd), 3.5, 10.0)
            i_sink = f"({vdiff(out, gnd)}*(2.0*{pwr_on}+1e-8))"
            add_bi("hall_sink", out, gnd, i_sink)
        else:
            add_res("hall_off", out, gnd, 1e8)
        return True

    if mid == "mcu.esp32_c3_supermini":
        gnd = node("gnd")
        n5v = node("5v")
        n3v3 = node("3v3")
        if is_wired("5v") and is_wired("3v3"):
            v_in = vdiff(n5v, gnd)
            v_reg = f"({_smooth_min(_smooth_max0(f'({v_in}-1.1)', 0.05), '3.3', 0.05)}*{_tanh_step(v_in, 2.0, 6.0)})"
            drive_pin_voltage("ldo_3v3", "3v3", gnd, v_reg, r_out=1.0)
        if is_wired("5v"):
            add_res("iq_5v", n5v, gnd, 200.0)
        if is_wired("3v3"):
            add_res("iq_3v3", n3v3, gnd, 150.0)
        for gp in ("gpio0", "gpio1", "gpio2", "gpio3", "gpio4", "gpio5", "gpio6", "gpio7", "gpio8", "gpio9", "gpio10", "gpio20", "gpio21"):
            if is_wired(gp):
                add_res(f"{gp}_hz", node(gp), gnd, 100000.0)
        return True

    if mid == "display.tft_st7735":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 1000.0)
        if is_wired("blk"):
            add_res("blk_pd", node("blk"), gnd, 1000.0)
        for p in ("scl", "sda", "res", "dc", "cs"):
            if is_wired(p):
                add_res(f"{p}_in", node(p), gnd, 100000.0)
        return True

    if mid == "actuator.bldc_motor":
        r_ph = max(0.05, float(values.get("phase_resistance", 1.0)))
        n_star = add_node("bldc_star")
        for ph in ("u", "v", "w"):
            if is_wired(ph):
                add_res(f"r_{ph}", node(ph), n_star, r_ph)
        add_res("star_bleed", n_star, "0", 1e6)
        return True

    if mid == "robotics.wheel":
        return True

    if mid == "driver.tb6612fng":
        vm = node("vm")
        vcc = node("vcc")
        gnd = node("gnd")
        for g_pin in ("gnd2", "gnd3"):
            if is_wired(g_pin):
                gn = node(g_pin)
                if gn != gnd:
                    add_res(f"{g_pin}_tie", gn, gnd, 0.01)
        add_res("iq_vcc", vcc, gnd, 10000.0)
        add_res("iq_vm", vm, gnd, 100000.0)
        for p in ("stby", "pwma", "ain1", "ain2", "pwmb", "bin1", "bin2"):
            add_res(f"{p}_pd", node(p), gnd, 100000.0)
        v_vm = vdiff(vm, gnd)
        pwr_on = _tanh_step(vdiff(vcc, gnd), 2.0, 10.0)
        stby_on = _tanh_step(vdiff(node("stby"), gnd), 1.4, 15.0)
        en = f"({pwr_on}*{stby_on})"
        pwma_hi = _tanh_step(vdiff(node("pwma"), gnd), 1.4, 15.0)
        ain1_hi = _tanh_step(vdiff(node("ain1"), gnd), 1.4, 15.0)
        ain2_hi = _tanh_step(vdiff(node("ain2"), gnd), 1.4, 15.0)
        drive_pin_voltage("ao1", "ao1", gnd, f"({v_vm}*{en}*{pwma_hi}*{ain1_hi}*(1.0-{ain2_hi}))", r_out=1.5)
        drive_pin_voltage("ao2", "ao2", gnd, f"({v_vm}*{en}*{pwma_hi}*{ain2_hi}*(1.0-{ain1_hi}))", r_out=1.5)
        pwmb_hi = _tanh_step(vdiff(node("pwmb"), gnd), 1.4, 15.0)
        bin1_hi = _tanh_step(vdiff(node("bin1"), gnd), 1.4, 15.0)
        bin2_hi = _tanh_step(vdiff(node("bin2"), gnd), 1.4, 15.0)
        drive_pin_voltage("bo1", "bo1", gnd, f"({v_vm}*{en}*{pwmb_hi}*{bin1_hi}*(1.0-{bin2_hi}))", r_out=1.5)
        drive_pin_voltage("bo2", "bo2", gnd, f"({v_vm}*{en}*{pwmb_hi}*{bin2_hi}*(1.0-{bin1_hi}))", r_out=1.5)
        return True

    if mid == "sensor.vl53l0x":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 2000.0)
        for p in ("scl", "sda", "gpio1", "xshut"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 10000.0)
        return True

    if mid == "sensor.gy271_compass":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 5000.0)
        for p in ("scl", "sda"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 4700.0)
        if is_wired("drdy"):
            add_res("drdy_pu", node("drdy"), vcc, 100000.0)
        return True

    if mid == "source.lipo_3s":
        pos = node("positive")
        neg = node("negative")
        v_nom = max(3.0, float(values.get("voltage", 11.1)))
        v_cell = v_nom / 3.0
        r_int = max(float(values.get("internal_resistance", 0.03)), 0.005)
        c1 = add_node("lipo_c1")
        c2 = add_node("lipo_c2")
        c3 = add_node("lipo_c3")
        add_bv("cell1", c1, neg, f"{v_cell:.6f}")
        add_bv("cell2", c2, c1, f"{v_cell:.6f}")
        add_bv("cell3", c3, c2, f"{v_cell:.6f}")
        add_res("esr", pos, c3, r_int)
        if is_wired("bal_neg") and node("bal_neg") != neg:
            add_res("bal0", node("bal_neg"), neg, 0.05)
        if is_wired("bal_1"):
            add_res("bal1", node("bal_1"), c1, 0.05)
        if is_wired("bal_2"):
            add_res("bal2", node("bal_2"), c2, 0.05)
        if is_wired("bal_pos") and node("bal_pos") != pos:
            add_res("bal3", node("bal_pos"), pos, 0.05)
        return True

    if mid == "power.lm2596_buck":
        in_p = node("in_pos")
        in_n = node("in_neg")
        out_p = node("out_pos")
        out_n = node("out_neg")
        if in_n != out_n:
            add_res("gnd_link", in_n, out_n, 0.01)
        add_res("iq", in_p, in_n, 10000.0)
        v_tgt = max(1.25, float(values.get("vout_target", 5.0)))
        dropout = max(0.2, float(values.get("dropout", 1.2)))
        v_in = vdiff(in_p, in_n)
        v_avail = _smooth_max0(f"({v_in}-{dropout:.6f})", 0.05)
        v_reg = f"({_smooth_min(v_avail, f'{v_tgt:.6f}', 0.05)}*{_tanh_step(v_in, 2.2, 6.0)})"
        drive_pin_voltage("vout", "out_pos", out_n, v_reg, r_out=0.2)
        return True

    if mid == "sensor.pi_camera":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 500.0)
        for p in ("scl", "sda"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 10000.0)
        if is_wired("csi"):
            add_res("csi_in", node("csi"), gnd, 100000.0)
        return True

    if mid == "sensor.ttp223":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 100000.0)
        touched = int(round(float(values.get("touched", values.get("pressed", 0)))))
        v_span = vdiff(vcc, gnd)
        pwr_on = _tanh_step(v_span, 2.0, 10.0)
        if touched:
            drive_pin_voltage("out", "out", gnd, f"({v_span}*{pwr_on})", r_out=100.0)
        else:
            drive_pin_voltage("out", "out", gnd, "0.0", r_out=100.0)
        return True

    if mid == "switch.limit":
        com = node("com")
        no = node("no")
        nc = node("nc")
        pressed = int(round(float(values.get("pressed", 0))))
        add_res("sw_no", com, no, 0.05 if pressed else 1e8)
        add_res("sw_nc", com, nc, 1e8 if pressed else 0.05)
        return True

    if mid == "switch.rocker":
        na = node("a")
        nb = node("b")
        raw_c = values.get("closed", None)
        closed = (float(raw_c) > 0.5) if raw_c is not None else (float(values.get("position", 0)) > 0.5)
        add_res("sw_rk", na, nb, 0.05 if closed else 1e8)
        return True

    if mid == "passive.slide_potentiometer":
        n1 = node("1")
        n2 = node("2")
        n3 = node("3")
        r_tot = max(float(values.get("resistance", 10000.0)), 1.0)
        pos = float(values.get("position", 0.5))
        if pos > 1.0:
            pos /= 100.0
        pos = max(0.0, min(1.0, pos))
        add_res("r12", n1, n2, max(1.0, r_tot * pos))
        add_res("r23", n2, n3, max(1.0, r_tot * (1.0 - pos)))
        return True

    if mid == "source.battery_18650":
        pos = node("positive")
        neg = node("negative")
        v_nom = float(values.get("voltage", 3.7))
        r_int = max(float(values.get("internal_resistance", 0.05)), 0.005)
        n_int = add_node("b18_int")
        add_bv("vcell", n_int, neg, f"{v_nom:.6f}")
        add_res("esr", pos, n_int, r_int)
        return True

    if mid == "sensor.joystick":
        vcc = node("vcc")
        gnd = node("gnd")
        sw = node("sw")
        add_res("iq", vcc, gnd, 5000.0)
        x_pos = min(max(float(values.get("x", 0.5)), 0.0), 1.0)
        y_pos = min(max(float(values.get("y", 0.5)), 0.0), 1.0)
        pressed = int(round(float(values.get("pressed", 0))))
        v_span = vdiff(vcc, gnd)
        drive_pin_voltage("vrx", "vrx", gnd, f"({v_span}*{x_pos:.6f})", r_out=500.0)
        drive_pin_voltage("vry", "vry", gnd, f"({v_span}*{y_pos:.6f})", r_out=500.0)
        add_res("sw", sw, gnd, 10.0 if pressed else 1e8)
        return True

    if mid == "sensor.bmp280":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 10000.0)
        for p in ("scl", "sda", "csb", "sdo"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 100000.0)
        return True

    if mid == "sensor.hx711":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 1000.0)
        v_span = vdiff(vcc, gnd)
        pwr_on = _tanh_step(v_span, 2.5, 10.0)
        add_res("sck_in", node("sck"), gnd, 1e6)
        drive_pin_voltage("dt", "dt", gnd, f"({v_span}*(1.0-{pwr_on}))", r_out=50.0)
        return True

    if mid == "interface.microsd_module":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 500.0)
        for p in ("cs", "sck", "mosi"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 100000.0)
        if is_wired("miso"):
            drive_pin_voltage("miso", "miso", gnd, vdiff(vcc, gnd), r_out=1000.0)
        return True

    _t0 = float(window_start_time or 0.0)
    if not math.isfinite(_t0) or _t0 < 0.0:
        _t0 = 0.0
    _t_abs = f"(time+{_t0:.12g})" if _t0 > 0.0 else "time"

    def _sin_time_expr(freq_hz: float) -> str:
        if _t0 > 0.0:
            _ph0 = (freq_hz * _t0) % 1.0
            return f"sin(6.28318530718*({freq_hz}*time+{_ph0:.12g}))"
        return f"sin(6.28318530718*{freq_hz}*time)"

    if mid in {"source.clock", "digital.clock"}:
        n_out = node("out")
        gnd = node("gnd") if is_wired("gnd") else "0"
        freq = max(0.1, float(values.get("frequency_hz", values.get("frequency", 1000.0))))
        duty = max(0.0, min(1.0, float(values.get("duty_cycle", values.get("duty", 0.5)))))
        v_def = float(values.get("voltage", values.get("high_voltage", values.get("amplitude", 5.0))))
        if is_wired("vcc"):
            v_span = vdiff(node("vcc"), gnd)
            en_thresh = f"(0.4*({v_span}))"
        else:
            v_span = f"{v_def:.12g}"
            en_thresh = f"{0.4 * v_def:.12g}"
        if is_wired("en"):
            en_ok = _tanh_step(f"(({vdiff(node('en'), gnd)})-({en_thresh}))", 0.0, 20.0)
        else:
            en_ok = "1.0"
        if n_out != gnd:
            if analysis_type == "transient":
                if duty <= 0.0:
                    clk_hi = "0.0"
                elif duty >= 1.0:
                    clk_hi = "1.0"
                elif abs(duty - 0.5) <= 1e-6:
                    clk_hi = _tanh_step(_sin_time_expr(freq), 0.0, 20.0)
                else:
                    _alpha = math.pi * duty
                    _slope = min(60.0, 20.0 / max(math.sin(_alpha), 0.3))
                    if _t0 > 0.0:
                        _ph0 = (freq * _t0) % 1.0
                        _arg = f"6.28318530718*({freq}*time+{_ph0:.12g})-{_alpha:.12g}"
                    else:
                        _arg = f"6.28318530718*{freq}*time-{_alpha:.12g}"
                    clk_hi = _tanh_step(f"cos({_arg})-({math.cos(_alpha):.12g})", 0.0, round(_slope, 4))
            else:
                clk_hi = f"{duty:.12g}"
            v_rel = f"(({v_span})*({en_ok})*({clk_hi}))"
            n_int = add_node("clk_int")
            abs_out = f"(V({gnd})+{v_rel})" if gnd != "0" else v_rel
            elements.append(
                AnalogElement(
                    instance_id=f"B_{cid}_CLK",
                    model_id=model.id,
                    element_type="B",
                    positive_node=n_int,
                    negative_node="0",
                    nodes=[n_int, "0"],
                    parameters={"source_kind": "V", "expression": abs_out},
                )
            )
            elements.append(
                AnalogElement(
                    instance_id=f"R_{cid}_ROUT",
                    model_id=model.id,
                    element_type="R",
                    positive_node=n_int,
                    negative_node=n_out,
                    nodes=[n_int, n_out],
                    parameters={"resistance": 25.0},
                )
            )
        return True

    if mid == "ic.ds3231":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 10000.0)
        v_span = vdiff(vcc, gnd)
        for p in ("scl", "sda", "sqw", "32k"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 10000.0)
        if analysis_type == "transient":
            pwr_on = _tanh_step(v_span, 2.3, 10.0)
            if is_wired("sqw"):
                drive_pin_voltage("sqw", "sqw", gnd, f"({v_span}*{pwr_on}*0.5*(1+tanh(20*{_sin_time_expr(1.0)})))", r_out=100.0)
            if is_wired("32k"):
                drive_pin_voltage("32k", "32k", gnd, f"({v_span}*{pwr_on}*0.5*(1+tanh(20*{_sin_time_expr(32768.0)})))", r_out=100.0)
        return True

    if mid == "display.max7219_matrix":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 200.0)
        for p in ("din", "cs", "clk"):
            if is_wired(p):
                add_res(f"{p}_in", node(p), gnd, 100000.0)
        return True

    if mid == "display.tm1637":
        vcc = node("vcc")
        gnd = node("gnd")
        add_res("iq", vcc, gnd, 500.0)
        for p in ("clk", "dio"):
            if is_wired(p):
                add_res(f"{p}_pu", node(p), vcc, 10000.0)
        return True

    if mid == "semiconductor.triac_bt136":
        mt1 = node("mt1")
        mt2 = node("mt2")
        gate = node("gate")
        vg_m1 = vdiff(gate, mt1)
        gate_on = f"(0.5*(1+tanh(20*(sqrt(({vg_m1})*({vg_m1})+1e-4)-1.0))))"
        add_bi("gate_cur", gate, mt1, f"(({vg_m1})*(0.01*{gate_on}+1e-8))")
        add_bi("mt_cond", mt2, mt1, f"({vdiff(mt2, mt1)}*(5.0*{gate_on}+1e-8))")
        return True

    if mid == "semiconductor.tip120":
        b = node("base")
        c = node("collector")
        e = node("emitter")
        vbe = vdiff(b, e)
        on = _tanh_step(vbe, 1.2, 20.0)
        add_bi("be_cur", b, e, f"(({vbe})*(0.002*{on}+1e-8))")
        add_bi("ce_cond", c, e, f"({vdiff(c, e)}*(2.0*{on}+1e-8))")
        return True

    if mid == "ic.pc817":
        a = node("anode")
        k = node("cathode")
        c = node("collector")
        e = node("emitter")
        vak = vdiff(a, k)
        led_on = _tanh_step(vak, 1.1, 20.0)
        add_bi("led_cur", a, k, f"(({vak})*(0.02*{led_on}+1e-8))")
        add_bi("pt_cond", c, e, f"({vdiff(c, e)}*(0.05*{led_on}+1e-8))")
        return True

    if mid == "switch.reed_switch":
        closed = int(round(float(values.get("closed", 0))))
        add_res("reed", node("a"), node("b"), 0.01 if closed else 1e9)
        return True

    if mid == "switch.toggle_spdt":
        pos = int(round(float(values.get("position", 0))))
        com = node("common")
        add_res("sw_a", com, node("a"), 0.01 if pos == 0 else 1e9)
        add_res("sw_b", com, node("b"), 0.01 if pos != 0 else 1e9)
        return True

    if mid == "passive.trimmer_pot":
        r_tot = max(float(values.get("resistance", 10000.0)), 1.0)
        pos = min(max(float(values.get("position", 0.5)), 0.001), 0.999)
        add_res("r12", node("1"), node("2"), r_tot * pos)
        add_res("r23", node("2"), node("3"), r_tot * (1.0 - pos))
        return True

    if mid == "passive.tantalum_capacitor":
        c_val = max(float(values.get("capacitance", 10e-6)), 1e-12)
        p_pos = node("positive")
        p_neg = node("negative")
        add_cap("ctant", p_pos, p_neg, c_val)
        add_res("rleak", p_pos, p_neg, 1e8)
        return True

    if mid == "passive.crystal_hc49":
        xin = node("xin")
        xout = node("xout")
        add_cap("cxtal", xin, xout, 18e-12)
        add_res("rxtal", xin, xout, 1e6)
        return True

    if mid == "passive.varistor_mov":
        vclamp = max(float(values.get("clamping_voltage", 18.0)), 1.0)
        va = node("a")
        vb = node("b")
        vab = vdiff(va, vb)
        clamp_on = f"(0.5*(1+tanh(10*(sqrt(({vab})*({vab})+1e-4)-{vclamp}))))"
        add_bi("mov", va, vb, f"(({vab})*(1.0*{clamp_on}+1e-8))")
        return True

    if mid == "passive.glass_fuse":
        blown = int(round(float(values.get("blown", 0))))
        add_res("fuse", node("a"), node("b"), 1e9 if blown else 0.05)
        return True

    if mid == "semiconductor.bridge_rectifier":
        vp = node("plus")
        vm = node("minus")
        for ac_pin in ("ac1", "ac2"):
            vac = node(ac_pin)
            vd_hi = vdiff(vac, vp)
            on_hi = _tanh_step(vd_hi, 0.7, 25.0)
            add_bi(f"{ac_pin}_hi", vac, vp, f"(({vd_hi})*(0.5*{on_hi}+1e-8))")
            vd_lo = vdiff(vm, vac)
            on_lo = _tanh_step(vd_lo, 0.7, 25.0)
            add_bi(f"{ac_pin}_lo", vm, vac, f"(({vd_lo})*(0.5*{on_lo}+1e-8))")
        return True

    if mid == "semiconductor.schottky_diode":
        vf = float(values.get("forward_voltage", 0.32))
        va = node("anode")
        vk = node("cathode")
        vak = vdiff(va, vk)
        on = _tanh_step(vak, vf, 25.0)
        add_bi("schottky", va, vk, f"(({vak})*(0.5*{on}+1e-8))")
        return True

    # -----------------------------------------------------------------------
    # 1. Voltage Regulators (LM7805, LM317, AMS1117-3.3V)
    # -----------------------------------------------------------------------
    if mid in {"ic.lm7805", "ic.lm317", "ic.ams1117_3v3"}:
        vin = node("vin")
        vout = node("vout")
        gnd = node("gnd", "0") if mid != "ic.lm317" else "0"
        add_res("iq", vin, gnd, 10000.0)

        v_in_rel = vdiff(vin, gnd)
        dropout = 0.8 if mid == "ic.ams1117_3v3" else 1.2
        v_avail = _smooth_max0(f"({v_in_rel}-{dropout})", 0.01)

        if mid == "ic.lm317":
            adj = node("adj")
            add_res("adj_bias", adj, gnd, 1e6)
            if is_wired("adj"):
                v_target = f"(V({adj})+1.25)"
            else:
                v_target = str(float(values.get("vout_target", 3.3)))
        else:
            v_target = str(float(values.get("vout_target", 5.0 if mid == "ic.lm7805" else 3.3)))

        v_reg = _smooth_min(v_avail, v_target, 0.0025)
        drive_pin_voltage("vout", "vout", gnd, v_reg, r_out=0.05)
        return True

    # -----------------------------------------------------------------------
    # 2. Operational Amplifiers & Comparators (LM358, LM741, TL072, LM393)
    # -----------------------------------------------------------------------
    if mid in {"semiconductor.opamp_ideal", "ic.opamp"}:
        def _first_port(*cands: str) -> str | None:
            for pid in cands:
                if pid in port_nodes:
                    return pid
            return None

        p_vpos = _first_port("positive_supply", "vcc", "v_pos", "v+")
        p_vneg = _first_port("negative_supply", "vee", "v_neg", "v-", "gnd")
        p_inp = _first_port("non_inverting", "in_pos", "in+", "vp")
        p_inn = _first_port("inverting", "in_neg", "in-", "vn")
        p_out = _first_port("output", "out")

        vpos = port_nodes[p_vpos] if p_vpos else add_node("def_vpos")
        vneg = port_nodes[p_vneg] if p_vneg else "0"
        if not any(is_wired(p) for p in ("positive_supply", "vcc", "v_pos", "v+")):
            add_bv("def_vcc", vpos, vneg, "15.0")
        add_res("iq", vpos, vneg, 10000.0)

        np = port_nodes[p_inp] if p_inp else "0"
        nn = port_nodes[p_inn] if p_inn else "0"
        no = port_nodes[p_out] if p_out else "0"
        gain = max(1.0, float(values.get("gain", values.get("open_loop_gain", 100000.0))))
        r_in = max(1e3, float(values.get("input_resistance", 1e12)))
        r_out = max(0.01, float(values.get("output_resistance", 10.0)))

        add_res("ch1_rin", np, nn, r_in)
        add_res("ch1_rinp", np, vneg, 1e9)
        add_res("ch1_rinn", nn, vneg, 1e9)

        if p_out and no != vneg:
            # Dominant-pole compensation (1 ohm || 10 nF -> 10 ns pole) preserves exact DC gain
            # while preventing ngspice TRAN initial-timepoint stiffness on ch1_int.
            n_comp = add_node("ch1_comp")
            eff_gain = min(gain, 5000.0)
            v_mid = f"(0.5*(V({vpos})+V({vneg})))"
            v_span = f"(0.5*sqrt((V({vpos})-V({vneg}))*(V({vpos})-V({vneg}))+0.04))"
            raw_arg = f"(({eff_gain}*(V({np})-V({nn})))/{v_span})"
            safe_arg = f"(20.0*({raw_arg})/sqrt(400.0+({raw_arg})*({raw_arg})))"
            v_target = f"(1e-3*({v_mid}+{v_span}*tanh({safe_arg})))"
            add_bi("ch1_gm", "0", n_comp, v_target)
            add_res("ch1_rcomp", n_comp, "0", 1000.0)
            add_cap("ch1_ccomp", n_comp, "0", 3e-10)

            out_int = add_node("ch1_int")
            add_bv("ch1_drv", out_int, "0", f"V({n_comp})")
            add_res("ch1_rout", out_int, no, r_out)
        return True

    if mid in {"ic.lm358", "ic.lm741", "ic.tl072", "ic.lm393"}:
        vpos_pin = "v_pos" if mid in {"ic.lm741", "ic.tl072"} else "vcc"
        vneg_pin = "v_neg" if mid in {"ic.lm741", "ic.tl072"} else "gnd"
        vpos = node(vpos_pin)
        vneg = node(vneg_pin)

        # Default bench rails if user left supply pins unwired
        if not is_wired(vpos_pin):
            default_vcc = 12.0 if mid in {"ic.lm741", "ic.tl072"} else 5.0
            add_bv("def_vcc", vpos, vneg, str(default_vcc))
        add_res("iq", vpos, vneg, 5000.0)

        channels = (
            [("ch1", "in_pos", "in_neg", "out")]
            if mid == "ic.lm741"
            else [("ch1", "in1_pos", "in1_neg", "out1"), ("ch2", "in2_pos", "in2_neg", "out2")]
        )
        gain = min(float(values.get("open_loop_gain", 5000.0)), 5000.0)

        for ch_name, p_in, n_in, p_out in channels:
            if not (is_wired(p_out) or is_wired(p_in) or is_wired(n_in)):
                continue
            np = node(p_in)
            nn = node(n_in)
            no = node(p_out)
            add_res(f"{ch_name}_rinp", np, vneg, 1e7)
            add_res(f"{ch_name}_rinn", nn, vneg, 1e7)

            if mid == "ic.lm393":
                # Open-collector comparator: sinks low to gnd when V+ < V-, high-Z when V+ > V-
                sink_on = f"(1-{_tanh_step(f'V({np})-V({nn})', 0.0, 200.0)})"
                i_sink = f"((V({no})-V({vneg}))*(0.2*{sink_on}+1e-7))"
                add_bi(f"{ch_name}_oc", no, vneg, i_sink)
            else:
                v_raw = f"(V({vneg})+{gain}*(V({np})-V({nn})))"
                v_clamped = _smooth_clamp(v_raw, f"V({vneg})", f"V({vpos})")
                drive_pin_voltage(ch_name, p_out, vneg, f"({v_clamped}-V({vneg}))", r_out=10.0)
                if no != vneg:
                    add_cap(f"{ch_name}_cout", no, vneg, 2e-8)
        return True

    # -----------------------------------------------------------------------
    # 3. 555 Precision Timers (NE555, NE556)
    # -----------------------------------------------------------------------
    if mid in {"ic.ne555", "ic.ne556", "timer.ne555"}:
        vcc = node("vcc")
        gnd = node("gnd")
        if gnd != "0":
            add_res("gnd_lk", gnd, "0", 1e9)
        if not is_wired("vcc") and vcc != gnd:
            v_int = add_node("def_vcc_int")
            elements.append(AnalogElement(
                instance_id=f"V_{cid}_def_vcc",
                model_id=mid,
                element_type="V",
                positive_node=v_int,
                negative_node=gnd,
                nodes=[v_int, gnd],
                parameters={"voltage": 5.0},
            ))
            add_res("def_vcc_r", v_int, vcc, 1.0)
        add_res("iq", vcc, gnd, 5000.0)

        units = (
            [("u1", "trig", "thresh", "ctrl", "reset", "disch", "out")]
            if mid in {"ic.ne555", "timer.ne555"}
            else [
                ("u1", "trig1", "thresh1", "ctrl1", "reset1", "disch1", "out1"),
                ("u2", "trig2", "thresh2", "ctrl2", "reset2", "disch2", "out2"),
            ]
        )
        freq = max(float(values.get("frequency_hz") or 10.0), 0.1)

        for uname, p_trig, p_th, p_ctrl, p_rst, p_disch, p_out in units:
            n_trig = node(p_trig)
            n_th = node(p_th)
            n_ctrl = node(p_ctrl)
            n_rst = node(p_rst)
            n_disch = node(p_disch)

            add_res(f"{uname}_rdiv_top", vcc, n_ctrl, 5000.0)
            add_res(f"{uname}_rdiv_bot", n_ctrl, gnd, 10000.0)
            add_res(f"{uname}_rst_pu", vcc, n_rst, 100000.0)
            add_res(f"{uname}_trig_in", n_trig, gnd, 1e7)
            add_res(f"{uname}_th_in", n_th, gnd, 1e7)
            add_res(f"{uname}_disch_lk", n_disch, gnd, 1e9)

            if not is_wired(p_trig) and not is_wired(p_th):
                rst_ok = _tanh_step(vdiff(n_rst, gnd), 0.8, 20.0)
                if analysis_type == "transient":
                    sq = _tanh_step(_sin_time_expr(float(freq)), 0.0, 20.0)
                    v_out_expr = f"((V({vcc})-V({gnd}))*{rst_ok}*{sq})"
                else:
                    v_out_expr = f"((V({vcc})-V({gnd}))*{rst_ok})"
                out_ext = node(p_out)
                if out_ext != gnd:
                    out_int = add_node(f"{uname}_out_int")
                    abs_out = f"(V({gnd})+{v_out_expr})" if gnd != "0" else v_out_expr
                    add_bv(f"{uname}_out_src", out_int, "0", abs_out)
                    add_res(f"{uname}_out_rout", out_int, out_ext, 10.0)
                continue

            nq = add_node(f"{uname}_q")
            add_cap(f"{uname}_cq", nq, gnd, 4e-10)
            add_res(f"{uname}_rq_lk", nq, gnd, 1e6)

            v_q = vdiff(nq, gnd)
            v_rst = vdiff(n_rst, gnd)
            v_up = vdiff(n_ctrl, gnd)
            v_lo = f"(0.5*({v_up}))"
            v_th = vdiff(n_th, gnd)
            v_tr = vdiff(n_trig, gnd)

            rst_ext = "0.0" if n_rst == vcc else f"(1-{_tanh_step(v_rst, 0.8, 40.0)})"
            th_hi = _tanh_step(f"({v_th}-{v_up})", 0.0, 80.0)
            tr_lo = f"(1-{_tanh_step(f'({v_tr}-{v_lo})', 0.0, 80.0)})"

            d_rst = f"(1-(1-{rst_ext})*(1-{th_hi}))"
            d_set = f"((1-{d_rst})*{tr_lo})"

            q_hi = _tanh_step(v_q, 0.5, 40.0)
            bistable = f"(0.42*({v_q})*(1-({v_q}))*(2*({v_q})-1))"
            kick = f"(1e-3*tanh(1e6*{_t_abs}))" if analysis_type == "transient" else "0.0"
            i_latch = f"(0.12*({d_set}*(1-({v_q}))-{d_rst}*({v_q}))+{bistable}+{kick})"
            add_bi(f"{uname}_latch", gnd, nq, i_latch)

            v_out_expr = f"((V({vcc})-V({gnd}))*{q_hi})"
            out_ext = node(p_out)
            if out_ext != gnd:
                out_int = add_node(f"{uname}_out_int")
                abs_out = f"(V({gnd})+{v_out_expr})" if gnd != "0" else v_out_expr
                add_bv(f"{uname}_out_src", out_int, "0", abs_out)
                add_res(f"{uname}_out_rout", out_int, out_ext, 10.0)

            if is_wired(p_disch) and n_disch != gnd:
                disch_on = f"(1-{_tanh_step(v_q, 0.45, 40.0)})"
                i_disch = f"({vdiff(n_disch, gnd)}*(0.5*{disch_on}+1e-9))"
                add_bi(f"{uname}_disch", n_disch, gnd, i_disch)
        return True

    # -----------------------------------------------------------------------
    # 4. Motor & Load Drivers (L293D, ULN2003, A4988)
    # -----------------------------------------------------------------------
    if mid == "ic.l293d":
        gnd = node("gnd1")
        vcc1 = node("vcc1")
        vcc2 = node("vcc2")
        if not is_wired("vcc1"):
            add_bv("def_vcc1", vcc1, gnd, "5.0")
        if not is_wired("vcc2"):
            add_bv("def_vcc2", vcc2, gnd, "12.0")
        add_res("iq_log", vcc1, gnd, 5000.0)
        add_res("iq_mot", vcc2, gnd, 10000.0)

        bridges = [
            ("ch1", "en1", "in1", "out1"),
            ("ch2", "en1", "in2", "out2"),
            ("ch3", "en2", "in3", "out3"),
            ("ch4", "en2", "in4", "out4"),
        ]
        for bname, p_en, p_in, p_out in bridges:
            if not is_wired(p_out):
                continue
            n_en = node(p_en)
            n_in = node(p_in)
            n_out = node(p_out)
            add_res(f"{bname}_en_pd", n_en, gnd, 1e6)
            add_res(f"{bname}_in_pd", n_in, gnd, 1e6)

            en_hi = _tanh_step(f"V({n_en})-V({gnd})", 2.0, 20.0)
            in_hi = _tanh_step(f"V({n_in})-V({gnd})", 2.0, 20.0)
            v_target = f"(V({gnd})+(V({vcc2})-V({gnd}))*{in_hi})"
            # Active push-pull drive when EN=HIGH, high-Z (1e-7 S) when EN=LOW
            i_drv = f"(({v_target}-V({n_out}))*(2.0*{en_hi}+1e-7))"
            add_bi(f"{bname}_drv", gnd, n_out, i_drv)
        return True

    if mid == "ic.uln2003":
        gnd = node("gnd")
        com = node("com")
        add_res("com_leak", com, gnd, 1e7)
        for ch in range(1, 8):
            if not (is_wired(f"in{ch}") or is_wired(f"out{ch}")):
                continue
            n_in = node(f"in{ch}")
            n_out = node(f"out{ch}")
            add_res(f"in{ch}_pd", n_in, gnd, 1e6)
            on = _tanh_step(f"V({n_in})-V({gnd})", 1.4, 20.0)
            i_sink = f"((V({n_out})-V({gnd}))*(0.65*{on}+1e-8))"
            add_bi(f"sink{ch}", n_out, gnd, i_sink)
        return True

    if mid == "ic.a4988":
        gnd_l = node("gnd_log")
        gnd_m = node("gnd_mot")
        add_res("gnd_bond", gnd_l, gnd_m, 0.01)
        vdd = node("vdd")
        vmot = node("vmot")
        if not is_wired("vdd"):
            add_bv("def_vdd", vdd, gnd_l, "5.0")
        if not is_wired("vmot"):
            add_bv("def_vmot", vmot, gnd_m, "12.0")

        n_en = node("en")
        n_step = node("step")
        n_dir = node("dir")
        add_res("en_pd", n_en, gnd_l, 1e6)
        add_res("step_pd", n_step, gnd_l, 1e6)
        add_res("dir_pd", n_dir, gnd_l, 1e6)

        enabled = f"(1-{_tanh_step(f'V({n_en})-V({gnd_l})', 2.0, 20.0)})"
        dir_sign = f"(2*{_tanh_step(f'V({n_dir})-V({gnd_l})', 2.0, 20.0)}-1)"

        if analysis_type == "transient":
            step_hi = _tanh_step(f"V({n_step})-V({gnd_l})", 2.0, 20.0)
            phase = f"(6.28318530718*25.0*{_t_abs}*{step_hi}*{dir_sign})"
            a_hi = _tanh_step(f"cos({phase})", 0.0, 10.0)
            b_hi = _tanh_step(f"sin({phase})", 0.0, 10.0)
        else:
            a_hi = "1.0"
            b_hi = "1.0"

        vm_span = vdiff(vmot, gnd_m)
        drive_pin_voltage("1a", "1a", gnd_m, f"({vm_span}*{enabled}*{a_hi})", r_out=0.5)
        drive_pin_voltage("1b", "1b", gnd_m, f"({vm_span}*{enabled}*(1-{a_hi}))", r_out=0.5)
        drive_pin_voltage("2a", "2a", gnd_m, f"({vm_span}*{enabled}*{b_hi})", r_out=0.5)
        drive_pin_voltage("2b", "2b", gnd_m, f"({vm_span}*{enabled}*(1-{b_hi}))", r_out=0.5)
        return True


    def logic_hi(pin_name: str, vcc_n: str, gnd_n: str) -> str:
        npin = node(pin_name)
        if npin == vcc_n:
            return "1.0"
        if npin == gnd_n:
            return "0.0"
        return _tanh_step(f"{vdiff(npin, gnd_n)}-0.5*{vdiff(vcc_n, gnd_n)}", 0.0, 25.0)

    # -----------------------------------------------------------------------
    # 5. 74HC Combinational Logic Gates (Native XSPICE Event-Driven C Models)
    # -----------------------------------------------------------------------
    if mid in {"ic.74hc00", "ic.74hc02", "ic.74hc04", "ic.74hc08", "ic.74hc32", "ic.74hc86"}:
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        use_xspice = (analysis_type == "transient" and gnd == "0")
        if use_xspice:
            v_hi = float((initial_voltages or {}).get(vcc, 5.0))
            v_hi = v_hi if v_hi > 2.0 else 5.0
            add_raw("adc_m", f".model xs_adc_{cid} adc_bridge(in_low={0.35*v_hi:.3f} in_high={0.65*v_hi:.3f})")
            add_raw("dac_m", f".model xs_dac_{cid} dac_bridge(out_low=0.0 out_high={v_hi:.3f} out_undef=0.0 t_rise=12n t_fall=12n)")
            gmap = {
                "ic.74hc08": "d_and",
                "ic.74hc00": "d_nand",
                "ic.74hc32": "d_or",
                "ic.74hc02": "d_nor",
                "ic.74hc86": "d_xor",
                "ic.74hc04": "d_inverter",
            }
            add_raw("gate_m", f".model xs_g_{cid} {gmap[mid]}(rise_delay=10n fall_delay=10n)")

        if mid == "ic.74hc04":
            for idx in range(1, 7):
                pa, py = f"a{idx}", f"y{idx}"
                if (not is_wired(py) and analysis_type == "transient") or node(py) == gnd:
                    continue
                na = node(pa)
                add_res(f"{pa}_in", na, gnd, 1e7)
                if use_xspice:
                    da, dy = f"d_{cid}_{pa}", f"d_{cid}_{py}"
                    int_n = add_node(f"{py}_int")
                    add_raw(f"adc_{idx}", f"a_adc_{cid}_{idx} [{na}] [{da}] xs_adc_{cid}")
                    add_raw(f"g_{idx}", f"a_g_{cid}_{idx} {da} {dy} xs_g_{cid}")
                    add_raw(f"dac_{idx}", f"a_dac_{cid}_{idx} [{dy}] [{int_n}] xs_dac_{cid}")
                    add_res(f"{py}_rout", int_n, node(py), 25.0)
                else:
                    a = logic_hi(pa, vcc, gnd)
                    drive_pin_voltage(py, py, gnd, f"({v_sup}*{pwr_ok}*(1-{a}))", r_out=25.0)
        else:
            for idx in range(1, 5):
                pa, pb, py = f"a{idx}", f"b{idx}", f"y{idx}"
                if (not is_wired(py) and analysis_type == "transient") or node(py) == gnd:
                    continue
                na, nb = node(pa), node(pb)
                add_res(f"{pa}_in", na, gnd, 1e7)
                add_res(f"{pb}_in", nb, gnd, 1e7)
                if use_xspice:
                    da, db, dy = f"d_{cid}_{pa}", f"d_{cid}_{pb}", f"d_{cid}_{py}"
                    int_n = add_node(f"{py}_int")
                    add_raw(f"adc_{idx}", f"a_adc_{cid}_{idx} [{na} {nb}] [{da} {db}] xs_adc_{cid}")
                    add_raw(f"g_{idx}", f"a_g_{cid}_{idx} [{da} {db}] {dy} xs_g_{cid}")
                    add_raw(f"dac_{idx}", f"a_dac_{cid}_{idx} [{dy}] [{int_n}] xs_dac_{cid}")
                    add_res(f"{py}_rout", int_n, node(py), 25.0)
                else:
                    a = logic_hi(pa, vcc, gnd)
                    b = logic_hi(pb, vcc, gnd)
                    if mid == "ic.74hc08":
                        gate = f"({a}*{b})"
                    elif mid == "ic.74hc00":
                        gate = f"(1-{a}*{b})"
                    elif mid == "ic.74hc32":
                        gate = f"({a}+{b}-{a}*{b})"
                    elif mid == "ic.74hc02":
                        gate = f"((1-{a})*(1-{b}))"
                    else:
                        gate = f"({a}*(1-{b})+(1-{a})*{b})"
                    drive_pin_voltage(py, py, gnd, f"({v_sup}*{pwr_ok}*{gate})", r_out=25.0)
        return True

    # -----------------------------------------------------------------------
    # 6. Decoders (74HC138 3-to-8 Line Decoder, 74LS47 BCD-to-7-Segment)
    # -----------------------------------------------------------------------
    if mid == "ic.74hc138":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("a", "b", "c", "g2a", "g2b"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)
        add_res("g1_pu", node("g1"), vcc if not is_wired("g1") else gnd, 1e5 if not is_wired("g1") else 1e7)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        a = logic_hi("a", vcc, gnd)
        b = logic_hi("b", vcc, gnd)
        c = logic_hi("c", vcc, gnd)
        g1 = logic_hi("g1", vcc, gnd)
        g2a = logic_hi("g2a", vcc, gnd)
        g2b = logic_hi("g2b", vcc, gnd)
        en = f"({g1}*(1-{g2a})*(1-{g2b}))"

        for k in range(8):
            m0 = a if (k & 1) else f"(1-{a})"
            m1 = b if (k & 2) else f"(1-{b})"
            m2 = c if (k & 4) else f"(1-{c})"
            sel_k = f"({en}*{m0}*{m1}*{m2})"
            # Active-LOW outputs y0..y7
            if is_wired(f"y{k}") or analysis_type != "transient":
                drive_pin_voltage(f"y{k}", f"y{k}", gnd, f"({v_sup}*{pwr_ok}*(1-{sel_k}))", r_out=25.0)
        return True


    # === MGIXLAB_DISPLAY_LOADS_START ===
    if mid == "display.seven_segment":
        com_n = node("com") if is_wired("com") else "0"
        for seg in ("da", "db", "dc", "dd", "de", "df", "dg", "dp"):
            if is_wired(seg):
                add_res(f"{seg}_load", node(seg), com_n, 10000.0)
        return True

    if mid == "display.lcd_character":
        vcc = node("vcc") if (is_wired("vcc") or is_wired("vdd")) else "0"
        gnd = node("gnd") if (is_wired("gnd") or is_wired("vss")) else "0"
        if vcc != gnd:
            add_res("lcd_pwr", vcc, gnd, 2500.0)

        # Pin 3 (VO / V0) contrast input (high-Z divider so pot wiper sets VO cleanly)
        n_vo = node("vo")
        if vcc != gnd:
            add_res("vo_pu", n_vo, vcc, 1e6)
            add_res("vo_pd", n_vo, gnd, 1e7)

        # Pins 15 & 16 (LED_A / LED_K) backlight LED (~2.6V knee, ~100 ohm dynamic resistance)
        n_la = node("led_a")
        n_lk = node("led_k")
        if n_la != "0":
            add_res("led_la_lk", n_la, "0", 1e8)
        if n_lk != "0":
            add_res("led_lk_lk", n_lk, "0", 1e8)
        if n_la != n_lk:
            v_led = vdiff(n_la, n_lk)
            i_led = f"(0.01*{_smooth_max0(f'({v_led}-2.6)', 0.0004)}+1e-9*({v_led}))"
            add_bi("led_bl", n_la, n_lk, i_led)

        for p in ("rs", "rw", "en", "d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "data", "control", "sda", "scl"):
            if is_wired(p):
                add_res(f"{p}_in", node(p), gnd, 1e6)
        return True
    # === MGIXLAB_DISPLAY_LOADS_END ===

    if mid == "ic.74ls47":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("a", "b", "c", "d"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)
        for ctrl_pin in ("lt", "rbi", "bi_rbo"):
            add_res(f"{ctrl_pin}_pu", node(ctrl_pin), vcc, 1e5)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        a = logic_hi("a", vcc, gnd)
        b = logic_hi("b", vcc, gnd)
        c = logic_hi("c", vcc, gnd)
        d = logic_hi("d", vcc, gnd)
        lt = logic_hi("lt", vcc, gnd)
        bi = logic_hi("bi_rbo", vcc, gnd)

        minterms = {}
        for k in range(10):
            m0 = a if (k & 1) else f"(1-{a})"
            m1 = b if (k & 2) else f"(1-{b})"
            m2 = c if (k & 4) else f"(1-{c})"
            m3 = d if (k & 8) else f"(1-{d})"
            minterms[k] = f"({m0}*{m1}*{m2}*{m3})"

        seg_digits = {
            "a_seg": (0, 2, 3, 5, 6, 7, 8, 9),
            "b_seg": (0, 1, 2, 3, 4, 7, 8, 9),
            "c_seg": (0, 1, 3, 4, 5, 6, 7, 8, 9),
            "d_seg": (0, 2, 3, 5, 6, 8, 9),
            "e_seg": (0, 2, 6, 8),
            "f_seg": (0, 4, 5, 6, 8, 9),
            "g_seg": (2, 3, 4, 5, 6, 8, 9),
        }
        for seg_pin, digits in seg_digits.items():
            on_sum = "+".join(minterms[dig] for dig in digits)
            # Lamp test (lt=0) forces all segments ON; blanking (bi=0) forces all OFF; outputs are active-LOW
            seg_on = f"({bi}*(1-{lt}*(1-({on_sum}))))"
            if is_wired(seg_pin) or analysis_type != "transient":
                drive_pin_voltage(seg_pin, seg_pin, gnd, f"({v_sup}*{pwr_ok}*(1-{seg_on}))", r_out=25.0)
        return True

    def add_dff_stage(
        prefix: str,
        d_expr: str,
        clk_hi_expr: str,
        rst_hi_expr: str,
        gnd_n: str,
    ) -> str:
        """Master-slave D flip-flop with async active-high reset; returns slave state node."""
        nm = add_node(f"{prefix}_m")
        ns = add_node(f"{prefix}_s")
        add_cap(f"{prefix}_cm", nm, gnd_n, 2e-8)
        add_cap(f"{prefix}_cs", ns, gnd_n, 2e-8)

        not_rst = f"(1-({rst_hi_expr}))"
        # Master tracks D when CLK=LOW, freezes when CLK=HIGH
        i_m = (
            f"(-0.02*({rst_hi_expr})*V({nm})"
            f"+{not_rst}*(0.005*(1-({clk_hi_expr}))*(({d_expr})-V({nm}))-2e-8*V({nm})))"
        )
        # Slave samples master when CLK=HIGH, holds when CLK=LOW
        i_s = (
            f"(-0.02*({rst_hi_expr})*V({ns})"
            f"+{not_rst}*(0.005*({clk_hi_expr})*(V({nm})-V({ns}))-2e-8*V({ns})))"
        )
        add_bi(f"{prefix}_bm", gnd_n, nm, i_m)
        add_bi(f"{prefix}_bs", gnd_n, ns, i_s)
        return ns

    # -----------------------------------------------------------------------
    # 7. 74HC595 8-Bit Serial-In / Parallel-Out Shift Register
    # -----------------------------------------------------------------------
    if mid == "ic.74hc595":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("ser", "srclk", "rclk"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)
        add_res("srclr_pu", node("srclr"), vcc, 1e5)
        add_res("oe_pd", node("oe"), gnd, 1e5)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        ser_hi = logic_hi("ser", vcc, gnd)
        srclk_hi = logic_hi("srclk", vcc, gnd)
        rclk_hi = logic_hi("rclk", vcc, gnd)
        srclr_active = f"(1-{logic_hi('srclr', vcc, gnd)})"
        oe_en = f"(1-{logic_hi('oe', vcc, gnd)})"

        shift_nodes: list[str] = []
        prev_expr = ser_hi
        for bit in range(8):
            s_node = add_dff_stage(f"sr{bit}", prev_expr, srclk_hi, srclr_active, gnd)
            shift_nodes.append(s_node)
            prev_expr = _tanh_step(f"V({s_node})", 0.5, 20.0)

        # QH' always outputs bit 7 of shift register (non-tristate)
        qh_prime_bit = _tanh_step(f"V({shift_nodes[7]})", 0.5, 20.0)
        drive_pin_voltage("qh_prime", "qh_prime", gnd, f"({v_sup}*{pwr_ok}*{qh_prime_bit})", r_out=25.0)

        # Storage register latches on rising edge of RCLK; tri-state controlled by OE
        out_pins = ["qa", "qb", "qc", "qd", "qe", "qf", "qg", "qh"]
        for bit, out_pin in enumerate(out_pins):
            if not is_wired(out_pin):
                continue
            s_bit = _tanh_step(f"V({shift_nodes[bit]})", 0.5, 20.0)
            l_node = add_dff_stage(f"st{bit}", s_bit, rclk_hi, "0.0", gnd)
            l_bit = _tanh_step(f"V({l_node})", 0.5, 20.0)
            v_target = f"(V({gnd})+{v_sup}*{pwr_ok}*{l_bit})"
            n_out = node(out_pin)
            i_drv = f"(({v_target}-V({n_out}))*(0.04*{oe_en}+1e-8))"
            add_bi(f"{out_pin}_drv", gnd, n_out, i_drv)
        return True

    # -----------------------------------------------------------------------
    # 7b. 74HC74 Dual Positive-Edge-Triggered D-Type Flip-Flop (Native XSPICE)
    # -----------------------------------------------------------------------
    if mid in {"ic.d_flipflop", "digital.d_flipflop"}:
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        use_xspice = (analysis_type == "transient" and gnd == "0")
        if use_xspice:
            v_hi = float((initial_voltages or {}).get(vcc, 5.0))
            v_hi = v_hi if v_hi > 2.0 else 5.0
            add_raw("adc_m", f".model xs_adc_{cid} adc_bridge(in_low={0.35*v_hi:.3f} in_high={0.65*v_hi:.3f})")
            add_raw("dac_m", f".model xs_dac_{cid} dac_bridge(out_low=0.0 out_high={v_hi:.3f} out_undef=0.0 t_rise=15n t_fall=15n)")
            add_raw("inv_m", f".model xs_inv_{cid} d_inverter(rise_delay=10n fall_delay=10n)")

        units = [
            ("ff1", "d", "clk", "pre1", "clr1", "q", "q_bar"),
            ("ff2", "d2", "clk2", "pre2", "clr2", "q2", "q2_bar"),
        ]
        for uname, p_d, p_clk, p_pre, p_clr, p_q, p_qbar in units:
            if not (is_wired(p_q) or is_wired(p_qbar)):
                continue
            add_res(f"{uname}_d_pd", node(p_d), gnd, 1e7)
            add_res(f"{uname}_clk_pd", node(p_clk), gnd, 1e7)
            add_res(f"{uname}_pre_pu", node(p_pre), vcc, 1e5)
            add_res(f"{uname}_clr_pu", node(p_clr), vcc, 1e5)

            if use_xspice:
                init_map = initial_voltages or {}
                ic_bit = 0
                if is_wired(p_q) and float(init_map.get(node(p_q), 0.0)) > 0.5 * v_hi:
                    ic_bit = 1
                elif not is_wired(p_q) and is_wired(p_qbar) and node(p_qbar) in init_map and float(init_map[node(p_qbar)]) < 0.5 * v_hi:
                    ic_bit = 1
                add_raw(f"{uname}_dffm", f".model xs_dff_{cid}_{uname} d_dff(clk_delay=10n set_delay=10n reset_delay=10n ic={ic_bit})")

                a_ins = [node(p_d), node(p_clk)]
                d_ins = [f"d_{cid}_{uname}_d", f"d_{cid}_{uname}_clk"]
                set_sig = "NULL"
                rst_sig = "NULL"
                if is_wired(p_pre) and node(p_pre) != vcc:
                    d_pre_n = f"d_{cid}_{uname}_pre_n"
                    d_pre_hi = f"d_{cid}_{uname}_pre_hi"
                    a_ins.append(node(p_pre))
                    d_ins.append(d_pre_n)
                    add_raw(f"{uname}_preinv", f"a_preinv_{cid}_{uname} {d_pre_n} {d_pre_hi} xs_inv_{cid}")
                    set_sig = d_pre_hi
                if is_wired(p_clr) and node(p_clr) != vcc:
                    d_clr_n = f"d_{cid}_{uname}_clr_n"
                    d_clr_hi = f"d_{cid}_{uname}_clr_hi"
                    a_ins.append(node(p_clr))
                    d_ins.append(d_clr_n)
                    add_raw(f"{uname}_clrinv", f"a_clrinv_{cid}_{uname} {d_clr_n} {d_clr_hi} xs_inv_{cid}")
                    rst_sig = d_clr_hi

                add_raw(f"{uname}_adc", f"a_adc_{cid}_{uname} [{' '.join(a_ins)}] [{' '.join(d_ins)}] xs_adc_{cid}")
                dq = f"d_{cid}_{uname}_q"
                dqb = f"d_{cid}_{uname}_qb"
                add_raw(f"{uname}_dff", f"a_dff_{cid}_{uname} {d_ins[0]} {d_ins[1]} {set_sig} {rst_sig} {dq} {dqb} xs_dff_{cid}_{uname}")

                d_outs = []
                a_outs = []
                if is_wired(p_q) and node(p_q) != gnd:
                    q_int = add_node(f"{p_q}_int")
                    d_outs.append(dq)
                    a_outs.append(q_int)
                    add_res(f"{p_q}_rout", q_int, node(p_q), 25.0)
                if is_wired(p_qbar) and node(p_qbar) != gnd:
                    qb_int = add_node(f"{p_qbar}_int")
                    d_outs.append(dqb)
                    a_outs.append(qb_int)
                    add_res(f"{p_qbar}_rout", qb_int, node(p_qbar), 25.0)
                if d_outs:
                    add_raw(f"{uname}_dac", f"a_dac_{cid}_{uname} [{' '.join(d_outs)}] [{' '.join(a_outs)}] xs_dac_{cid}")
                continue

            d_hi = logic_hi(p_d, vcc, gnd)
            clk_hi = logic_hi(p_clk, vcc, gnd)
            pre_act = "0.0" if (not is_wired(p_pre) or node(p_pre) == vcc) else ("1.0" if node(p_pre) == gnd else f"(1-{logic_hi(p_pre, vcc, gnd)})")
            clr_act = "0.0" if (not is_wired(p_clr) or node(p_clr) == vcc) else ("1.0" if node(p_clr) == gnd else f"(1-{logic_hi(p_clr, vcc, gnd)})")
            async_act = "0.0" if (pre_act == "0.0" and clr_act == "0.0") else f"(1-(1-{pre_act})*(1-{clr_act}))"

            nm = add_node(f"{uname}_m")
            ns = add_node(f"{uname}_s")
            add_cap(f"{uname}_cm", nm, gnd, 2e-8)
            add_cap(f"{uname}_cs", ns, gnd, 2e-8)

            i_m = (
                f"(0.02*({pre_act}*(1-V({nm}))-{clr_act}*V({nm}))"
                f"+(1-{async_act})*(0.005*(1-({clk_hi}))*(({d_hi})-V({nm}))-2e-8*V({nm})))"
            )
            i_s = (
                f"(0.02*({pre_act}*(1-V({ns}))-{clr_act}*V({ns}))"
                f"+(1-{async_act})*(0.005*({clk_hi})*(V({nm})-V({ns}))-2e-8*V({ns})))"
            )
            add_bi(f"{uname}_bm", gnd, nm, i_m)
            add_bi(f"{uname}_bs", gnd, ns, i_s)

            q_bit = _tanh_step(f"V({ns})", 0.5, 20.0)
            both_async = f"({pre_act}*{clr_act})"
            q_logic = f"(1-(1-{q_bit})*(1-{both_async}))"
            qbar_logic = f"(1-{q_bit}*(1-{both_async}))"

            if is_wired(p_q):
                drive_pin_voltage(p_q, p_q, gnd, f"({v_sup}*{pwr_ok}*{q_logic})", r_out=25.0)
            if is_wired(p_qbar):
                drive_pin_voltage(p_qbar, p_qbar, gnd, f"({v_sup}*{pwr_ok}*{qbar_logic})", r_out=25.0)
        return True

    if mid == "digital.logic_gate":
        if not is_wired("y"):
            return True
        vcc_val = float(values.get("vcc", 5.0))
        gtype = str(values.get("gate_type", "AND")).strip().upper()
        add_res("a_in", node("a"), "0", 1e7)
        add_res("b_in", node("b"), "0", 1e7)
        a = _tanh_step("V(" + node("a") + ")", 0.5 * vcc_val, 25.0)
        b = _tanh_step("V(" + node("b") + ")", 0.5 * vcc_val, 25.0)
        if gtype == "NAND":
            gate = f"(1-{a}*{b})"
        elif gtype == "OR":
            gate = f"({a}+{b}-{a}*{b})"
        elif gtype == "NOR":
            gate = f"((1-{a})*(1-{b}))"
        elif gtype == "XOR":
            gate = f"({a}*(1-{b})+(1-{a})*{b})"
        elif gtype == "XNOR":
            gate = f"(1-({a}*(1-{b})+(1-{a})*{b}))"
        elif gtype in {"NOT", "INV"}:
            gate = f"(1-{a})"
        elif gtype in {"BUF", "BUFFER"}:
            gate = a
        else:
            gate = f"({a}*{b})"
        drive_pin_voltage("y", "y", "0", f"({vcc_val}*{gate})", r_out=25.0)
        return True

    # -----------------------------------------------------------------------
    # 8. CD4017 Johnson Decade Counter (10 Decoded Outputs + Carry Out)
    # -----------------------------------------------------------------------
    if mid == "ic.cd4017":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        add_res("clk_pd", node("clk"), gnd, 1e7)
        add_res("en_pd", node("en"), gnd, 1e5)
        add_res("rst_pd", node("rst"), gnd, 1e5)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        clk_hi = logic_hi("clk", vcc, gnd)
        en_lo = f"(1-{logic_hi('en', vcc, gnd)})"
        rst_hi = logic_hi("rst", vcc, gnd)
        eff_clk = f"({clk_hi}*{en_lo})"

        # 5-stage twisted-ring Johnson counter
        j_nodes: list[str] = []
        for idx in range(5):
            jn = add_node(f"j{idx}_s")
            j_nodes.append(jn)

        q_bits = [_tanh_step(f"V({jn})", 0.5, 20.0) for jn in j_nodes]
        d_exprs = [f"(1-{q_bits[4]})", q_bits[0], q_bits[1], q_bits[2], q_bits[3]]

        for idx in range(5):
            nm = add_node(f"j{idx}_m")
            ns = j_nodes[idx]
            add_cap(f"j{idx}_cm", nm, gnd, 2e-8)
            add_cap(f"j{idx}_cs", ns, gnd, 2e-8)
            not_rst = f"(1-({rst_hi}))"
            i_m = f"(-0.02*({rst_hi})*V({nm})+{not_rst}*(0.005*(1-({eff_clk}))*(({d_exprs[idx]})-V({nm}))-2e-8*V({nm})))"
            i_s = f"(-0.02*({rst_hi})*V({ns})+{not_rst}*(0.005*({eff_clk})*(V({nm})-V({ns}))-2e-8*V({ns})))"
            add_bi(f"j{idx}_bm", gnd, nm, i_m)
            add_bi(f"j{idx}_bs", gnd, ns, i_s)

        q0, q1, q2, q3, q4 = q_bits
        decoded = {
            "q0": f"((1-{q0})*(1-{q4}))",
            "q1": f"({q0}*(1-{q1}))",
            "q2": f"({q1}*(1-{q2}))",
            "q3": f"({q2}*(1-{q3}))",
            "q4": f"({q3}*(1-{q4}))",
            "q5": f"({q4}*{q0})",
            "q6": f"((1-{q0})*{q1})",
            "q7": f"((1-{q1})*{q2})",
            "q8": f"((1-{q2})*{q3})",
            "q9": f"((1-{q3})*{q4})",
            "co": f"(1-{q4})",
        }
        for out_pin, expr in decoded.items():
            if is_wired(out_pin):
                drive_pin_voltage(out_pin, out_pin, gnd, f"({v_sup}*{pwr_ok}*{expr})", r_out=50.0)
        return True

    # -----------------------------------------------------------------------
    # 9. CD4051 8-Channel Bidirectional Analog Multiplexer / Demultiplexer
    # -----------------------------------------------------------------------
    if mid == "ic.cd4051":
        vcc = node("vcc")
        gnd = node("gnd")
        vee = node("vee")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        if not is_wired("vee"):
            add_res("vee_gnd", vee, gnd, 0.01)
        else:
            add_res("vee_leak", vee, gnd, 1e7)
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("a", "b", "c", "inh"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.0, 20.0)
        a = logic_hi("a", vcc, gnd)
        b = logic_hi("b", vcc, gnd)
        c = logic_hi("c", vcc, gnd)
        inh = logic_hi("inh", vcc, gnd)
        en = f"({pwr_ok}*(1-{inh}))"

        n_com = node("com")
        add_res("com_leak", n_com, gnd, 1e9)

        for ch in range(8):
            if not is_wired(f"ch{ch}"):
                continue
            n_ch = node(f"ch{ch}")
            add_res(f"ch{ch}_leak", n_ch, gnd, 1e9)
            m0 = a if (ch & 1) else f"(1-{a})"
            m1 = b if (ch & 2) else f"(1-{b})"
            m2 = c if (ch & 4) else f"(1-{c})"
            sel = f"({en}*{m0}*{m1}*{m2})"
            # Bidirectional transmission gate: ~100 ohm ON, ~1 GOhm OFF
            i_sw = f"((V({n_ch})-V({n_com}))*(0.01*{sel}+1e-9))"
            add_bi(f"sw{ch}", n_ch, n_com, i_sw)
        return True

    def add_edge_counter(prefix: str, clk_hi: str, rst_hi: str, gnd_n: str, bits: int = 4) -> list[str]:
        """Ripple/synchronous edge counter returning bit state nodes [b0, b1, ...]."""
        bit_nodes: list[str] = []
        carry_clk = clk_hi
        for b in range(bits):
            ns = add_node(f"{prefix}_cnt{b}_s")
            bit_nodes.append(ns)
            q_b = _tanh_step(f"V({ns})", 0.5, 20.0)
            nm = add_node(f"{prefix}_cnt{b}_m")
            add_cap(f"{prefix}_cnt{b}_cm", nm, gnd_n, 2e-8)
            add_cap(f"{prefix}_cnt{b}_cs", ns, gnd_n, 2e-8)
            not_rst = f"(1-({rst_hi}))"
            i_m = f"(-0.02*({rst_hi})*V({nm})+{not_rst}*(0.005*(1-({carry_clk}))*((1-{q_b})-V({nm}))-2e-8*V({nm})))"
            i_s = f"(-0.02*({rst_hi})*V({ns})+{not_rst}*(0.005*({carry_clk})*(V({nm})-V({ns}))-2e-8*V({ns})))"
            add_bi(f"{prefix}_cnt{b}_bm", gnd_n, nm, i_m)
            add_bi(f"{prefix}_cnt{b}_bs", gnd_n, ns, i_s)
            # Next bit toggles on falling edge of current bit (rising edge of 1 - q_b)
            carry_clk = f"(1-{q_b})"
        return bit_nodes

    # -----------------------------------------------------------------------
    # 10. 4N35 Phototransistor Optocoupler
    # -----------------------------------------------------------------------
    if mid == "ic.4n35":
        na = node("anode")
        nk = node("cathode")
        nc = node("collector")
        ne = node("emitter")
        nb = node("base")

        for tag, pn in [("lka", na), ("lkk", nk), ("lkc", nc), ("lke", ne), ("lkb", nb)]:
            add_res(tag, pn, "0", 1e9)
        add_res("base_pd", nb, ne, 1e6)
        v_ak = vdiff(na, nk)
        i_led = f"(0.05*{_smooth_max0(f'{v_ak}-1.15', 0.0004)}+1e-9*{v_ak})"
        add_bi("ir_led", na, nk, i_led)

        v_ce = vdiff(nc, ne)
        ce_fwd = _tanh_step(v_ce, 0.05, 40.0)
        i_base = _smooth_max0(f"V({nb})-V({ne})-0.65", 0.001)
        i_ce = f"(({i_led}*1.0+100.0*{i_base})*{ce_fwd}+1e-9*{v_ce})"
        add_bi("photo_ce", nc, ne, i_ce)
        return True

    # -----------------------------------------------------------------------
    # 11. MAX232 Dual RS-232 Line Driver / Receiver with Charge Pump
    # -----------------------------------------------------------------------
    if mid == "ic.max232":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 2500.0)

        for cp_pin in ("c1_pos", "c1_neg", "c2_pos", "c2_neg"):
            add_res(f"{cp_pin}_leak", node(cp_pin), gnd, 1e5)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 3.0, 20.0)
        v_pump = _smooth_min(f"(1.8*{v_sup})", "10.0", 0.01)

        drive_pin_voltage("v_pos", "v_pos", gnd, f"({v_pump}*{pwr_ok})", r_out=50.0)
        drive_pin_voltage("v_neg", "v_neg", gnd, f"(-{v_pump}*{pwr_ok})", r_out=50.0)

        # TTL/CMOS -> RS-232 inverting drivers (T1IN -> T1OUT, T2IN -> T2OUT)
        for idx in (1, 2):
            tin = f"t{idx}in"
            tout = f"t{idx}out"
            add_res(f"{tin}_pu", node(tin), vcc, 4e5)
            in_hi = _tanh_step(f"V({node(tin)})-V({gnd})", 1.5, 20.0)
            rs_out = f"({v_pump}*{pwr_ok}*(1-2*{in_hi}))"
            drive_pin_voltage(tout, tout, gnd, rs_out, r_out=300.0)

        # RS-232 -> TTL/CMOS inverting receivers (R1IN -> R1OUT, R2IN -> R2OUT)
        for idx in (1, 2):
            rin = f"r{idx}in"
            rout = f"r{idx}out"
            add_res(f"{rin}_term", node(rin), gnd, 5000.0)
            rs_hi = _tanh_step(f"V({node(rin)})-V({gnd})", 1.5, 10.0)
            ttl_out = f"({v_sup}*{pwr_ok}*(1-{rs_hi}))"
            drive_pin_voltage(rout, rout, gnd, ttl_out, r_out=50.0)
        return True

    # -----------------------------------------------------------------------
    # 12. MCP3008 8-Channel 10-Bit SPI ADC
    # -----------------------------------------------------------------------
    if mid == "ic.mcp3008":
        vdd = node("vdd")
        dgnd = node("dgnd")
        agnd = node("agnd")
        vref = node("vref")
        if not is_wired("vdd"):
            add_bv("def_vdd", vdd, dgnd, "5.0")
        if not is_wired("vref"):
            add_res("vref_tie", vref, vdd, 0.01)
        else:
            add_res("vref_in", vref, agnd, 1e6)
        add_res("iq", vdd, dgnd, 5000.0)

        for ch in range(8):
            add_res(f"ch{ch}_in", node(f"ch{ch}"), agnd, 1e7)
        for dpin in ("cs", "clk", "din"):
            add_res(f"{dpin}_pd", node(dpin), dgnd, 1e7)

        v_sup = vdiff(vdd, dgnd)
        pwr_ok = _tanh_step(v_sup, 2.5, 20.0)
        cs_act = f"(1-{logic_hi('cs', vdd, dgnd)})"
        clk_hi = logic_hi("clk", vdd, dgnd)
        din_hi = logic_hi("din", vdd, dgnd)

        # Capture 5-bit SPI command frame (Start, SGL, D2, D1, D0) on CLK rising edges while CS=LOW
        cmd_bits: list[str] = []
        prev_d = din_hi
        for b in range(5):
            sn = add_dff_stage(f"spi_cmd{b}", prev_d, f"({clk_hi}*{cs_act})", f"(1-{cs_act})", dgnd)
            cmd_bits.append(sn)
            prev_d = _tanh_step(f"V({sn})", 0.5, 20.0)

        # When start bit has shifted to cmd_bits[4], cmd_bits[2..0] hold D2, D1, D0
        started = _tanh_step(f"V({cmd_bits[4]})", 0.5, 20.0)
        d2 = f"({started}*{_tanh_step(f'V({cmd_bits[2]})', 0.5, 20.0)})"
        d1 = f"({started}*{_tanh_step(f'V({cmd_bits[1]})', 0.5, 20.0)})"
        d0 = f"({started}*{_tanh_step(f'V({cmd_bits[0]})', 0.5, 20.0)})"

        v_ref_span = f"({_smooth_max0(f'V({vref})-V({agnd})', 0.01)}+0.1)"
        mux_terms = []
        for ch in range(8):
            m0 = d0 if (ch & 1) else f"(1-{d0})"
            m1 = d1 if (ch & 2) else f"(1-{d1})"
            m2 = d2 if (ch & 4) else f"(1-{d2})"
            v_ch = _smooth_max0(f"V({node(f'ch{ch}')})-V({agnd})", 0.0001)
            mux_terms.append(f"({m0}*{m1}*{m2}*({v_ch}))")

        v_sampled = "+".join(mux_terms)
        norm_ratio = _smooth_clamp(f"(({v_sampled})/({v_ref_span}))", "0.0", "1.0")

        # Count SPI clocks to serialize MSB-first 10-bit result onto DOUT
        cnt_nodes = add_edge_counter("spi_clk", clk_hi, f"(1-{cs_act})", dgnd, bits=4)
        c0 = _tanh_step(f"V({cnt_nodes[0]})", 0.5, 20.0)
        c1 = _tanh_step(f"V({cnt_nodes[1]})", 0.5, 20.0)
        c2 = _tanh_step(f"V({cnt_nodes[2]})", 0.5, 20.0)
        c3 = _tanh_step(f"V({cnt_nodes[3]})", 0.5, 20.0)

        # Extract 10 binary bits from norm_ratio (bit 9 = MSB down to bit 0 = LSB)
        dout_terms = []
        for k in range(16):
            sel_k = (
                f"({c0 if (k & 1) else f'(1-{c0})'}"
                f"*{c1 if (k & 2) else f'(1-{c1})'}"
                f"*{c2 if (k & 4) else f'(1-{c2})'}"
                f"*{c3 if (k & 8) else f'(1-{c3})'})"
            )
            if k < 6:
                bit_val = "0.0"
            else:
                bit_idx = 15 - k  # k=6 -> bit 9 (MSB), k=15 -> bit 0 (LSB)
                weight = 1 << bit_idx
                # Binary bit extraction: sin(pi * floor) smooth threshold via fractional remainder
                scaled = f"(({norm_ratio})*1024.0/{weight})"
                bit_val = _tanh_step(f"sin(3.14159265359*({scaled}))", 0.0, 20.0)
            dout_terms.append(f"({sel_k}*{bit_val})")

        dout_bit = "+".join(dout_terms)
        n_dout = node("dout")
        v_target = f"(V({dgnd})+{v_sup}*{pwr_ok}*({dout_bit}))"
        i_dout = f"(({v_target}-V({n_dout}))*(0.04*{cs_act}*{pwr_ok}+1e-8))"
        add_bi("dout_drv", dgnd, n_dout, i_dout)
        return True

    # -----------------------------------------------------------------------
    # 13. PCF8574 Remote 8-Bit I2C I/O Expander
    # -----------------------------------------------------------------------
    if mid == "ic.pcf8574":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("a0", "a1", "a2", "scl", "sda"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.5, 20.0)

        # Quasi-bidirectional ports P0..P7 with 100k weak pull-ups to VCC
        pin_changed_terms = []
        for idx in range(8):
            p_node = node(f"p{idx}")
            add_res(f"p{idx}_qpu", p_node, vcc, 100000.0)
            p_lo = f"(1-{logic_hi(f'p{idx}', vcc, gnd)})"
            pin_changed_terms.append(p_lo)

        # Active-low open-drain INT asserts whenever any P0..P7 is pulled low
        any_changed = _tanh_step("+".join(pin_changed_terms), 0.5, 20.0)
        n_int = node("int_pin")
        i_int = f"((V({n_int})-V({gnd}))*(0.05*{any_changed}*{pwr_ok}+1e-8))"
        add_bi("int_od", n_int, gnd, i_int)

        # Open-drain SDA ACK on 9th SCL clock pulse
        scl_hi = logic_hi("scl", vcc, gnd)
        cnt_nodes = add_edge_counter("i2c", scl_hi, f"(1-{pwr_ok})", gnd, bits=4)
        c0 = _tanh_step(f"V({cnt_nodes[0]})", 0.5, 20.0)
        c1 = _tanh_step(f"V({cnt_nodes[1]})", 0.5, 20.0)
        c2 = _tanh_step(f"V({cnt_nodes[2]})", 0.5, 20.0)
        c3 = _tanh_step(f"V({cnt_nodes[3]})", 0.5, 20.0)
        ack_slot = f"({c3}*(1-{c2})*(1-{c1})*(1-{c0}))"
        n_sda = node("sda")
        i_sda = f"((V({n_sda})-V({gnd}))*(0.05*{ack_slot}*{pwr_ok}+1e-8))"
        add_bi("sda_ack", n_sda, gnd, i_sda)
        return True

    # -----------------------------------------------------------------------
    # 14. DS1307 I2C Real-Time Clock with Square-Wave Output
    # -----------------------------------------------------------------------
    if mid == "ic.ds1307":
        vcc = node("vcc")
        vbat = node("vbat")
        gnd = node("gnd")
        if not is_wired("vcc") and not is_wired("vbat"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq_vcc", vcc, gnd, 10000.0)
        add_res("iq_vbat", vbat, gnd, 1e6)

        for xpin in ("x1", "x2"):
            add_res(f"{xpin}_bias", node(xpin), gnd, 1e7)
            add_cap(f"{xpin}_cload", node(xpin), gnd, 12.5e-12)
        for bpin in ("scl", "sda"):
            add_res(f"{bpin}_pd", node(bpin), gnd, 1e7)

        v_vcc = vdiff(vcc, gnd)
        v_bat = vdiff(vbat, gnd)
        vcc_ok = _tanh_step(v_vcc, 2.0, 20.0)
        bat_ok = _tanh_step(v_bat, 2.0, 20.0)
        osc_ok = f"(1-(1-{vcc_ok})*(1-{bat_ok}))"

        # Open-drain SQW output (default 1 Hz; configurable via frequency_hz parameter)
        sqw_hz = max(float(values.get("frequency_hz", 1.0)), 0.1)
        n_sqw = node("sqw")
        if analysis_type == "transient":
            sq_low = f"(1-{_tanh_step(_sin_time_expr(float(sqw_hz)), 0.0, 20.0)})"
        else:
            sq_low = "0.5"
        i_sqw = f"((V({n_sqw})-V({gnd}))*(0.04*{osc_ok}*{sq_low}+1e-8))"
        add_bi("sqw_od", n_sqw, gnd, i_sqw)

        # Open-drain SDA ACK when VCC active (I2C disabled on VBAT-only backup)
        scl_hi = logic_hi("scl", vcc, gnd)
        cnt_nodes = add_edge_counter("rtc_i2c", scl_hi, f"(1-{vcc_ok})", gnd, bits=4)
        c0 = _tanh_step(f"V({cnt_nodes[0]})", 0.5, 20.0)
        c1 = _tanh_step(f"V({cnt_nodes[1]})", 0.5, 20.0)
        c2 = _tanh_step(f"V({cnt_nodes[2]})", 0.5, 20.0)
        c3 = _tanh_step(f"V({cnt_nodes[3]})", 0.5, 20.0)
        ack_slot = f"({c3}*(1-{c2})*(1-{c1})*(1-{c0}))"
        n_sda = node("sda")
        i_sda = f"((V({n_sda})-V({gnd}))*(0.05*{ack_slot}*{vcc_ok}+1e-8))"
        add_bi("sda_ack", n_sda, gnd, i_sda)
        return True

    # -----------------------------------------------------------------------
    # 15. AT24C256 256-Kbit I2C Serial EEPROM
    # -----------------------------------------------------------------------
    if mid == "ic.at24c256":
        vcc = node("vcc")
        gnd = node("gnd")
        if not is_wired("vcc"):
            add_bv("def_vcc", vcc, gnd, "5.0")
        add_res("iq", vcc, gnd, 10000.0)

        for pin in ("a0", "a1", "a2", "wp", "scl", "sda"):
            add_res(f"{pin}_pd", node(pin), gnd, 1e7)

        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 1.8, 20.0)
        scl_hi = logic_hi("scl", vcc, gnd)
        cnt_nodes = add_edge_counter("eep_i2c", scl_hi, f"(1-{pwr_ok})", gnd, bits=4)
        c0 = _tanh_step(f"V({cnt_nodes[0]})", 0.5, 20.0)
        c1 = _tanh_step(f"V({cnt_nodes[1]})", 0.5, 20.0)
        c2 = _tanh_step(f"V({cnt_nodes[2]})", 0.5, 20.0)
        c3 = _tanh_step(f"V({cnt_nodes[3]})", 0.5, 20.0)
        ack_slot = f"({c3}*(1-{c2})*(1-{c1})*(1-{c0}))"
        n_sda = node("sda")
        i_sda = f"((V({n_sda})-V({gnd}))*(0.05*{ack_slot}*{pwr_ok}+1e-8))"
        add_bi("sda_ack", n_sda, gnd, i_sda)
        return True


    # =======================================================================
    # MGIXLAB_TWENTY_NEW_MODELS_SIMULATION
    # =======================================================================
    def add_bi_local(suffix: str, n1: str, n2: str, expr: str):
        if n1 == n2:
            return
        elements.append(AnalogElement(
            instance_id=f"B_{cid}_{suffix}",
            model_id=mid,
            element_type="B",
            positive_node=n1,
            negative_node=n2,
            nodes=[n1, n2],
            parameters={"source_kind": "I", "expression": expr},
        ))

    def add_vdc_local(suffix: str, n_pos: str, n_neg: str, volts: float):
        if n_pos == n_neg:
            return
        elements.append(AnalogElement(
            instance_id=f"V_{cid}_{suffix}",
            model_id=mid,
            element_type="V",
            positive_node=n_pos,
            negative_node=n_neg,
            nodes=[n_pos, n_neg],
            parameters={"voltage": float(volts)},
        ))

    def add_ind_local(suffix: str, n1: str, n2: str, henries: float):
        if n1 == n2:
            return
        elements.append(AnalogElement(
            instance_id=f"L_{cid}_{suffix}",
            model_id=mid,
            element_type="L",
            positive_node=n1,
            negative_node=n2,
            nodes=[n1, n2],
            parameters={"inductance": max(float(henries), 1e-9)},
        ))

    def add_diode_local(suffix: str, n_a: str, n_k: str, isat: float, n_coeff: float):
        if n_a == n_k:
            return
        elements.append(AnalogElement(
            instance_id=f"D_{cid}_{suffix}",
            model_id=mid,
            element_type="D",
            positive_node=n_a,
            negative_node=n_k,
            nodes=[n_a, n_k],
            parameters={"saturation_current": float(isat), "emission_coefficient": float(n_coeff)},
        ))

    if mid == "display.oled_ssd1306":
        vcc, gnd = node("vcc"), node("gnd")
        add_res("iq", vcc, gnd, 80.0)
        add_res("scl_in", node("scl"), gnd, 1e6)
        add_res("sda_in", node("sda"), gnd, 1e6)
        return True

    if mid == "display.neopixel_ring_12":
        vcc, gnd, din, dout = node("vcc"), node("gnd"), node("din"), node("dout")
        bright = max(0.0, min(100.0, float(values.get("brightness", 80.0)))) / 100.0
        r_load = max(85.0, 2000.0 - 1850.0 * bright)
        add_res("iq", vcc, gnd, r_load)
        add_res("din_in", din, gnd, 1e6)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 3.3, 15.0)
        n_buf = add_node("dout_buf")
        add_bv("dout_bv", n_buf, gnd, f"((V({din})-V({gnd}))*{pwr_ok})")
        add_res("dout_r", n_buf, dout, 33.0)
        return True

    if mid == "display.rgb_led":
        k = node("cathode")
        add_diode_local("r", node("red"), k, 1e-14, 1.8)
        add_diode_local("g", node("green"), k, 1e-18, 2.2)
        add_diode_local("b", node("blue"), k, 1e-19, 2.3)
        for ch in ("red", "green", "blue"):
            add_res(f"{ch}_leak", node(ch), k, 1e8)
        return True

    if mid == "sensor.ultrasonic_hcsr04":
        vcc, gnd, trig, echo = node("vcc"), node("gnd"), node("trig"), node("echo")
        dist = max(2.0, min(400.0, float(values.get("distance_cm", 25.0))))
        add_res("iq", vcc, gnd, 330.0)
        add_res("trig_pd", trig, gnd, 1e6)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 4.0, 15.0)
        ratio = dist / 400.0
        n_echo = add_node("echo_int")
        if analysis_type == "transient":
            t_echo = (2.0 * dist) / 34300.0
            pulse_env = f"(0.5*(1+tanh(4000*({_t_abs}-0.0005)))*0.5*(1-tanh(4000*({_t_abs}-{0.0005 + t_echo:.6f}))))"
            expr = f"({v_sup}*{pwr_ok}*{pulse_env})"
        else:
            expr = f"({v_sup}*{pwr_ok}*{ratio:.6f})"
        add_bv("echo_bv", n_echo, gnd, expr)
        add_res("echo_r", n_echo, echo, 33.0)
        return True

    if mid == "sensor.pir_hcsr501":
        vcc, gnd, out = node("vcc"), node("gnd"), node("out")
        motion = 1.0 if float(values.get("motion_detected", 1)) > 0.5 else 0.0
        v_hi = float(values.get("output_voltage", 3.3))
        add_res("iq", vcc, gnd, 10000.0)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 4.0, 15.0)
        n_out = add_node("out_int")
        add_bv("out_bv", n_out, gnd, f"(_min_val := {v_hi}; {v_hi}*{motion}*{pwr_ok})" if False else f"({v_hi}*{motion}*{pwr_ok})")
        add_res("out_r", n_out, out, 100.0)
        return True

    if mid == "sensor.dht22":
        vcc, gnd, data, nc = node("vcc"), node("gnd"), node("data"), node("nc")
        add_res("iq", vcc, gnd, 3300.0)
        add_res("pu", vcc, data, 4700.0)
        add_res("data_pd", data, gnd, 1e6)
        add_res("nc_pd", nc, gnd, 1e9)
        return True

    if mid == "sensor.mpu6050":
        vcc, gnd, scl, sda, intr = node("vcc"), node("gnd"), node("scl"), node("sda"), node("int")
        ax = float(values.get("accel_x_g", 0.0))
        ay = float(values.get("accel_y_g", 0.0))
        az = float(values.get("accel_z_g", 1.0))
        thresh = float(values.get("int_threshold_g", 1.5))
        mag = (ax * ax + ay * ay + az * az) ** 0.5
        int_active = 1.0 if mag > thresh else 0.0
        add_res("iq", vcc, gnd, 1200.0)
        add_res("scl_in", scl, gnd, 1e6)
        add_res("sda_in", sda, gnd, 1e6)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.3, 15.0)
        n_int = add_node("int_buf")
        add_bv("int_bv", n_int, gnd, f"(3.3*{int_active}*{pwr_ok})")
        add_res("int_r", n_int, intr, 100.0)
        return True

    if mid == "sensor.soil_moisture":
        vcc, gnd, aout, dout = node("vcc"), node("gnd"), node("aout"), node("dout")
        m_pct = max(0.0, min(100.0, float(values.get("moisture_pct", 45.0))))
        th_pct = max(0.0, min(100.0, float(values.get("threshold_pct", 35.0))))
        add_res("iq", vcc, gnd, 1000.0)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.8, 15.0)
        scale = 0.85 - 0.55 * (m_pct / 100.0)
        dry_alarm = 1.0 if m_pct < th_pct else 0.0
        n_ao, n_do = add_node("ao_int"), add_node("do_int")
        add_bv("ao_bv", n_ao, gnd, f"({v_sup}*{scale:.6f}*{pwr_ok})")
        add_bv("do_bv", n_do, gnd, f"({v_sup}*{dry_alarm}*{pwr_ok})")
        add_res("ao_r", n_ao, aout, 220.0)
        add_res("do_r", n_do, dout, 100.0)
        return True

    if mid == "sensor.gas_mq2":
        vcc, gnd, dout, aout = node("vcc"), node("gnd"), node("dout"), node("aout")
        ppm = max(0.0, float(values.get("gas_ppm", 120.0)))
        alarm_ppm = max(1.0, float(values.get("alarm_ppm", 400.0)))
        add_res("heater", vcc, gnd, 33.0)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 4.0, 15.0)
        ratio = ppm / (ppm + 500.0)
        alarm = 1.0 if ppm >= alarm_ppm else 0.0
        n_ao, n_do = add_node("ao_int"), add_node("do_int")
        add_bv("ao_bv", n_ao, gnd, f"({v_sup}*{ratio:.6f}*{pwr_ok})")
        add_bv("do_bv", n_do, gnd, f"({v_sup}*{alarm}*{pwr_ok})")
        add_res("ao_r", n_ao, aout, 220.0)
        add_res("do_r", n_do, dout, 100.0)
        return True

    if mid == "sensor.flex":
        angle = max(0.0, min(90.0, float(values.get("bend_angle_deg", 0.0))))
        r_flat = max(1.0, float(values.get("flat_resistance", 25000.0)))
        r_bent = max(1.0, float(values.get("bent_resistance", 100000.0)))
        r_eff = r_flat + (r_bent - r_flat) * (angle / 90.0)
        add_res("flex", node("p1"), node("p2"), r_eff)
        return True

    if mid == "sensor.force_fsr":
        force = max(0.0, float(values.get("force_n", 0.0)))
        r_idle = max(100.0, float(values.get("no_load_resistance", 1000000.0)))
        r_eff = r_idle if force <= 0.01 else max(150.0, min(r_idle, 4500.0 / force))
        add_res("fsr", node("p1"), node("p2"), r_eff)
        return True

    if mid == "sensor.ir_receiver":
        out, gnd, vcc = node("out"), node("gnd"), node("vcc")
        active = 1.0 if float(values.get("ir_signal", 0)) > 0.5 else 0.0
        add_res("iq", vcc, gnd, 2500.0)
        v_sup = vdiff(vcc, gnd)
        pwr_ok = _tanh_step(v_sup, 2.7, 15.0)
        n_out = add_node("ir_out")
        add_bv("ir_bv", n_out, gnd, f"({v_sup}*(1.0-{active})*{pwr_ok})")
        add_res("ir_r", n_out, out, 100.0)
        return True

    if mid == "switch.rotary_encoder":
        clk, dt, sw, vcc, gnd = node("clk"), node("dt"), node("sw"), node("vcc"), node("gnd")
        if not is_wired("vcc"):
            add_vdc_local("ref5", vcc, gnd, 5.0)
        step = int(round(float(values.get("step_position", 0)))) % 4
        pressed = float(values.get("button_pressed", 0)) > 0.5
        gray = [(1, 1), (0, 1), (0, 0), (1, 0)][step]
        add_res("pu_clk", vcc, clk, 10000.0)
        add_res("pu_dt", vcc, dt, 10000.0)
        add_res("pu_sw", vcc, sw, 10000.0)
        add_res("sw_clk", clk, gnd, 1e8 if gray[0] else 20.0)
        add_res("sw_dt", dt, gnd, 1e8 if gray[1] else 20.0)
        add_res("sw_btn", sw, gnd, 10.0 if pressed else 1e8)
        return True

    if mid == "switch.keypad_4x4":
        ar = int(round(float(values.get("active_row", 0))))
        ac = int(round(float(values.get("active_col", 0))))
        for idx in range(1, 5):
            add_res(f"r{idx}_leak", node(f"r{idx}"), "0", 1e9)
            add_res(f"c{idx}_leak", node(f"c{idx}"), "0", 1e9)
        if 1 <= ar <= 4 and 1 <= ac <= 4:
            add_res("key_short", node(f"r{ar}"), node(f"c{ac}"), 0.5)
        return True

    if mid == "switch.dip_4":
        for idx in range(1, 5):
            closed = float(values.get(f"sw{idx}", 0)) > 0.5
            na, nb = node(f"a{idx}"), node(f"b{idx}")
            add_res(f"ch{idx}", na, nb, 0.05 if closed else 1e9)
            add_res(f"a{idx}_leak", na, "0", 1e10)
            add_res(f"b{idx}_leak", nb, "0", 1e10)
        return True

    if mid == "actuator.relay_5v":
        vcc, gnd, pin_in = node("vcc"), node("gnd"), node("in")
        com, no, nc = node("com"), node("no"), node("nc")
        v_coil = max(1.0, float(values.get("coil_voltage", 5.0)))
        act_hi = float(values.get("active_high", 1)) > 0.5
        add_res("iq", vcc, gnd, 1000.0)
        add_res("in_pd", pin_in, gnd, 10000.0)
        add_res("com_leak", com, gnd, 1e9)
        add_res("no_leak", no, gnd, 1e9)
        add_res("nc_leak", nc, gnd, 1e9)
        v_sup = vdiff(vcc, gnd)
        v_in = vdiff(pin_in, gnd)
        pwr_ok = _tanh_step(v_sup, 0.7 * v_coil, 15.0)
        trig = _tanh_step(v_in, 2.0, 15.0) if act_hi else f"(1-{_tanh_step(v_in, 1.2, 15.0)})"
        on = f"({pwr_ok}*{trig})"
        add_bi_local("no_sw", com, no, f"((V({com})-V({no}))*(20.0*{on}+1e-8))")
        add_bi_local("nc_sw", com, nc, f"((V({com})-V({nc}))*(20.0*(1.0-{on})+1e-8))")
        return True

    if mid == "actuator.solenoid":
        r_coil = max(0.1, float(values.get("coil_resistance", 12.0)))
        l_coil = max(1e-6, float(values.get("coil_inductance", 0.015)))
        n_mid = add_node("sol_mid")
        add_res("rcoil", node("p1"), n_mid, r_coil)
        add_ind_local("lcoil", n_mid, node("p2"), l_coil)
        return True

    if mid == "driver.l298n_module":
        vms, gnd, v5 = node("vms"), node("gnd"), node("v5")
        vdrop = max(0.0, float(values.get("vdrop", 1.4)))
        add_res("vms_iq", vms, gnd, 10000.0)
        v_mot = vdiff(vms, gnd)
        reg_ok = _tanh_step(v_mot, 6.5, 10.0)
        if is_wired("v5"):
            n_5v = add_node("v5_reg")
            add_bv("v5_bv", n_5v, gnd, f"(5.0*{reg_ok})")
            add_res("v5_r", n_5v, v5, 25.0)
        for pin in ("in1", "in2", "in3", "in4", "ena", "enb"):
            add_res(f"{pin}_pd", node(pin), gnd, 50000.0)
        v_drive = _smooth_max0(f"({v_mot}-{vdrop})", 0.01)
        for ch_idx, (en_p, a_p, b_p, oa_p, ob_p) in enumerate([
            ("ena", "in1", "in2", "out1", "out2"),
            ("enb", "in3", "in4", "out3", "out4"),
        ], 1):
            if not (is_wired(oa_p) or is_wired(ob_p)):
                continue
            en_hi = _tanh_step(f"(V({node(en_p)})-V({gnd}))", 1.8, 15.0)
            a_hi = _tanh_step(f"(V({node(a_p)})-V({gnd}))", 1.8, 15.0)
            b_hi = _tanh_step(f"(V({node(b_p)})-V({gnd}))", 1.8, 15.0)
            na_int, nb_int = add_node(f"oa{ch_idx}"), add_node(f"ob{ch_idx}")
            add_bv(f"oa{ch_idx}_bv", na_int, gnd, f"({en_hi}*{a_hi}*{v_drive})")
            add_bv(f"ob{ch_idx}_bv", nb_int, gnd, f"({en_hi}*{b_hi}*{v_drive})")
            add_res(f"oa{ch_idx}_r", na_int, node(oa_p), 1.5)
            add_res(f"ob{ch_idx}_r", nb_int, node(ob_p), 1.5)
        return True

    if mid == "source.battery_9v":
        volts = float(values.get("voltage", 9.0))
        r_int = max(0.05, float(values.get("internal_resistance", 1.5)))
        n_int = add_node("bat_int")
        add_vdc_local("vbat", n_int, node("negative"), volts)
        add_res("rint", n_int, node("positive"), r_int)
        return True

    if mid == "source.solar_panel":
        pos, neg = node("positive"), node("negative")
        isc = max(0.0, float(values.get("isc", 0.25)))
        irr = max(0.0, float(values.get("irradiance_wm2", 800.0)))
        iph = isc * (irr / 1000.0)
        n_pv = add_node("pv_int")
        if iph > 1e-9:
            add_bi_local("iph", neg, n_pv, f"({iph:.8f})")
        add_diode_local("pv_d", n_pv, neg, 1e-9, 12.0)
        add_res("pv_rsh", n_pv, neg, 5000.0)
        add_res("pv_rs", n_pv, pos, 1.2)
        return True

    return False
