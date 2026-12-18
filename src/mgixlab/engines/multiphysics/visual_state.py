import re
import math
from typing import Any


def _sample_timeline(times: list[float], values: list[float], max_frames: int = 100) -> list[float]:
    if not values:
        return []
    if len(values) <= max_frames:
        return [round(v, 4) for v in values]
    step = (len(values) - 1) / (max_frames - 1)
    return [round(values[int(round(i * step))], 4) for i in range(max_frames)]


def _estimate_frequency(times: list[float], voltages: list[float]) -> float:
    if len(times) < 4 or len(voltages) != len(times):
        return 0.0
    v_min, v_max = min(voltages), max(voltages)
    if (v_max - v_min) < 0.8:
        return 0.0
    mid = 0.5 * (v_min + v_max)
    rising_times = []
    for i in range(1, len(voltages)):
        if voltages[i - 1] < mid <= voltages[i]:
            rising_times.append(times[i])
    if len(rising_times) < 2:
        return 0.0
    avg_period = (rising_times[-1] - rising_times[0]) / (len(rising_times) - 1)
    return round(1.0 / max(avg_period, 1e-9), 1)


def _extract_servo_pulses(times: list[float], voltages: list[float]) -> list[tuple[float, float]]:
    """Return list of (pulse_center_time_s, pulse_width_us) with linear edge interpolation."""
    if len(times) < 4 or len(voltages) != len(times):
        return []
    v_min, v_max = min(voltages), max(voltages)
    if (v_max - v_min) < 1.0:
        return []
    mid = 0.5 * (v_min + v_max)
    pulses: list[tuple[float, float]] = []
    t_rise: float | None = None
    for i in range(1, len(voltages)):
        v0, v1 = voltages[i - 1], voltages[i]
        t0, t1 = times[i - 1], times[i]
        if v0 < mid <= v1:
            frac = (mid - v0) / max(v1 - v0, 1e-12)
            t_rise = t0 + frac * (t1 - t0)
        elif v0 >= mid > v1 and t_rise is not None:
            frac = (v0 - mid) / max(v0 - v1, 1e-12)
            t_fall = t0 + frac * (t1 - t0)
            pw_us = (t_fall - t_rise) * 1e6
            if 400.0 <= pw_us <= 2600.0:
                pulses.append((0.5 * (t_rise + t_fall), pw_us))
            t_rise = None
    return pulses


def _pw_to_angle(pw_us: float) -> int:
    clamped = max(544.0, min(2400.0, pw_us))
    angle = int(round(((clamped - 544.0) / (2400.0 - 544.0)) * 180.0))
    return max(0, min(180, angle))


def _decode_servo_angle(times: list[float], voltages: list[float]) -> tuple[int, int]:
    """Decode 50 Hz servo pulse width (544..2400 us -> 0..180 deg) from signal waveform."""
    pulses = _extract_servo_pulses(times, voltages)
    if not pulses:
        if len(times) < 4 or len(voltages) != len(times):
            return 90, 1500
        v_min, v_max = min(voltages), max(voltages)
        if (v_max - v_min) < 1.0:
            return 90, 1500
        mid = 0.5 * (v_min + v_max)
        high_frac = sum(1 for v in voltages if v >= mid) / len(voltages)
        est_us = int(round(max(544.0, min(2400.0, high_frac * 20000.0))))
        return _pw_to_angle(est_us), est_us
    last_us = int(round(pulses[-1][1]))
    return _pw_to_angle(last_us), last_us


def _decode_servo_timeline(
    times: list[float],
    voltages: list[float],
    sampled_times: list[float],
    fallback_angle: int,
) -> list[float]:
    """Map decoded PWM pulses onto sampled_times so sweeps animate smoothly."""
    n_out = max(len(sampled_times), 1)
    pulses = _extract_servo_pulses(times, voltages)
    if not pulses:
        return [float(fallback_angle)] * n_out
    if len(pulses) == 1 or not sampled_times:
        return [float(_pw_to_angle(pulses[-1][1]))] * n_out
    timeline: list[float] = []
    p_idx = 0
    for ts in sampled_times:
        while p_idx + 1 < len(pulses) and pulses[p_idx + 1][0] <= ts:
            p_idx += 1
        timeline.append(float(_pw_to_angle(pulses[p_idx][1])))
    return timeline


def evaluate_mcu_electrical_safety(
    ir,
    analysis_type: str,
    measurements: list | None = None,
    series: list | None = None,
    parsed_values: dict[str, float] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Check GPIO 40mA pin current limits, 200mA total current, and 3.6V/5.5V overvoltage limits."""
    specs_map: dict[str, dict] = ir.analysis_settings.get("_mcu_electrical_specs") or {}
    mcu_telemetry: dict[str, dict] = ir.analysis_settings.get("_mcu_telemetry") or {}
    if not specs_map:
        return {}

    dc_nodes: dict[str, float] = {"0": 0.0}
    if parsed_values:
        for k, v in parsed_values.items():
            clean = k.lower().replace("v(", "").replace(")", "").strip()
            dc_nodes[clean] = float(v)
    for m in measurements or []:
        name = getattr(m, "name", "")
        val = float(getattr(m, "value", 0.0))
        if ":" in name:
            dc_nodes[name.split(":", 1)[1].lower()] = val

    tran_nodes: dict[str, list[float]] = {}
    for s in series or []:
        name = getattr(s, "name", "")
        if ":" in name:
            tran_nodes[name.split(":", 1)[1].lower()] = list(getattr(s, "y", []))

    def node_vals(nid: str | None) -> list[float]:
        if not nid or nid == "0":
            return [0.0]
        key = nid.lower()
        if analysis_type == "transient" and key in tran_nodes and tran_nodes[key]:
            return tran_nodes[key]
        if key in dc_nodes:
            return [dc_nodes[key]]
        return [0.0]

    alerts_by_mcu: dict[str, list[dict[str, Any]]] = {}

    for mcu_id, spec in specs_map.items():
        alerts: list[dict[str, Any]] = []
        max_pin_ma = float(spec["max_pin_ma"])
        max_total_ma = float(spec["max_total_ma"])
        max_pin_v = float(spec["max_pin_v"])
        total_peak_ma = 0.0

        for pin_id, pinfo in spec.get("pins", {}).items():
            v_pin_list = node_vals(pinfo["pin_node"])
            if len(v_pin_list) >= 12:
                sorted_abs = sorted(abs(v) for v in v_pin_list)
                peak_v = sorted_abs[-2]
            else:
                peak_v = max(abs(v) for v in v_pin_list) if v_pin_list else 0.0

            if peak_v > max_pin_v:
                alerts.append({
                    "code": "GPIO_OVERVOLTAGE",
                    "pin": pin_id.upper(),
                    "measured": f"{peak_v:.2f} V",
                    "limit": f"{max_pin_v:.1f} V",
                    "message": f"Pin {pin_id.upper()} exposed to {peak_v:.2f} V (exceeds {max_pin_v:.1f} V max limit on {spec['model_name']} — add a voltage divider or level shifter!).",
                })

            if pinfo.get("is_output") and pinfo.get("int_node"):
                v_int_list = node_vals(pinfo["int_node"])
                n = max(len(v_int_list), len(v_pin_list))
                if len(v_int_list) == 1 and n > 1:
                    v_int_list = v_int_list * n
                if len(v_pin_list) == 1 and n > 1:
                    v_pin_list = v_pin_list * n
                r_out = float(pinfo["r_out"])
                currents_ma = [abs(vi - vp) / r_out * 1000.0 for vi, vp in zip(v_int_list, v_pin_list)]
                peak_ma = max(currents_ma) if currents_ma else 0.0
                total_peak_ma += peak_ma

                if mcu_id in mcu_telemetry and pin_id in mcu_telemetry[mcu_id].get("pin_states", {}):
                    mcu_telemetry[mcu_id]["pin_states"][pin_id]["current_ma"] = round(peak_ma, 1)

                if peak_ma > max_pin_ma:
                    alerts.append({
                        "code": "GPIO_OVERCURRENT",
                        "pin": pin_id.upper(),
                        "measured": f"{peak_ma:.1f} mA",
                        "limit": f"{max_pin_ma:.0f} mA",
                        "message": f"Pin {pin_id.upper()} sourcing/sinking {peak_ma:.1f} mA (exceeds {max_pin_ma:.0f} mA GPIO absolute max — add a series resistor or transistor driver!).",
                    })

        if total_peak_ma > max_total_ma:
            alerts.append({
                "code": "MCU_TOTAL_CURRENT_EXCEEDED",
                "pin": "VCC/GND",
                "measured": f"{total_peak_ma:.1f} mA",
                "limit": f"{max_total_ma:.0f} mA",
                "message": f"Total GPIO current {total_peak_ma:.1f} mA exceeds {max_total_ma:.0f} mA package limit.",
            })

        alerts_by_mcu[mcu_id] = alerts
        if mcu_id in mcu_telemetry:
            mcu_telemetry[mcu_id]["electrical_alerts"] = alerts

    return alerts_by_mcu


def compute_component_visual_states(
    ir,
    analysis_type: str,
    measurements: list | None = None,
    series: list | None = None,
    parsed_values: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute live visual & electromechanical states (LED glow, DC motor RPM/torque, Servo angle, buzzer, switches)."""
    port_nodes: dict[str, dict[str, str]] = ir.analysis_settings.get("_component_port_nodes") or {}
    comp_meta: dict[str, dict[str, Any]] = ir.analysis_settings.get("_component_meta") or {}

    dc_nodes: dict[str, float] = {"0": 0.0}
    if parsed_values:
        for k, v in parsed_values.items():
            clean = k.lower().replace("v(", "").replace(")", "").strip()
            dc_nodes[clean] = float(v)
    for m in measurements or []:
        name = getattr(m, "name", "")
        val = float(getattr(m, "value", 0.0))
        if ":" in name:
            node_id = name.split(":", 1)[1].lower()
            dc_nodes[node_id] = val

    tran_times: list[float] = []
    tran_nodes: dict[str, list[float]] = {}
    for s in series or []:
        name = getattr(s, "name", "")
        x_vals = list(getattr(s, "x", []))
        y_vals = list(getattr(s, "y", []))
        if not tran_times and x_vals:
            tran_times = x_vals
        if ":" in name:
            node_id = name.split(":", 1)[1].lower().strip()
            tran_nodes[node_id] = y_vals
        elif name.lower().startswith("v(") and name.endswith(")"):
            node_id = name[2:-1].lower().strip()
            tran_nodes[node_id] = y_vals
    if tran_times:
        tran_nodes["0"] = [0.0] * len(tran_times)

    def _solve_ir_fallback_nodes() -> dict[str, float]:
        """Solve exact DC nodal voltages from ir.elements (V/I/B sources + R dividers/loads)."""
        def _num(raw) -> float | None:
            if raw is None or isinstance(raw, bool):
                return None
            if isinstance(raw, (int, float)):
                return float(raw)
            m = re.match(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*[vVaA]?\s*$", str(raw))
            return float(m.group(1)) if m else None

        nodes: set[str] = {"0"}
        resistors: list[tuple[str, str, float]] = []
        vsources: list[tuple[str, str, float]] = []
        isources: list[tuple[str, str, float]] = []
        for el in getattr(ir, "elements", []) or []:
            etype = str(getattr(el, "element_type", "")).upper()
            el_nodes = [str(x).lower() for x in (getattr(el, "nodes", None) or []) if x is not None]
            p_raw = getattr(el, "positive_node", None) or (el_nodes[0] if len(el_nodes) >= 1 else "0")
            n_raw = getattr(el, "negative_node", None) or (el_nodes[1] if len(el_nodes) >= 2 else "0")
            p = str(p_raw).lower()
            n = str(n_raw).lower()
            params = getattr(el, "parameters", {}) or {}
            nodes.add(p)
            nodes.add(n)
            if etype == "R":
                r_val = _num(params.get("resistance")) or 1e6
                resistors.append((p, n, max(r_val, 1e-3)))
            elif etype.startswith("V") or etype in {"DC", "VSOURCE"}:
                v_val = None
                for k_v in ("voltage", "dc_voltage", "dc_value", "v_dc", "dc", "value", "v", "v_high", "v1", "amplitude"):
                    v_val = _num(params.get(k_v))
                    if v_val is not None:
                        break
                if v_val is None:
                    for val in params.values():
                        v_val = _num(val)
                        if v_val is not None:
                            break
                vsources.append((p, n, float(v_val or 0.0)))
            elif etype.startswith("I"):
                i_val = _num(params.get("current")) or _num(params.get("dc")) or _num(params.get("value")) or 0.0
                isources.append((p, n, i_val))
            elif etype == "B":
                skind = str(params.get("source_kind", "V")).upper()
                b_val = None
                for k_b in ("expression", "expr", "formula", "value", "voltage", "current", "dc"):
                    b_val = _num(params.get(k_b))
                    if b_val is not None:
                        break
                if b_val is not None:
                    if skind == "I":
                        isources.append((p, n, b_val))
                    else:
                        vsources.append((p, n, b_val))

        non_gnd = sorted(n for n in nodes if n != "0")
        if not non_gnd:
            return {"0": 0.0}
        idx_map = {n: i for i, n in enumerate(non_gnd)}
        n_vars = len(non_gnd)
        m_vs = len(vsources)
        dim = n_vars + m_vs
        A = [[0.0] * dim for _ in range(dim)]
        b = [0.0] * dim

        for p, n, r_val in resistors:
            g = 1.0 / max(r_val, 1e-6)
            if p in idx_map:
                i = idx_map[p]
                A[i][i] += g
                if n in idx_map:
                    A[i][idx_map[n]] -= g
            if n in idx_map:
                j = idx_map[n]
                A[j][j] += g
                if p in idx_map:
                    A[j][idx_map[p]] -= g

        for p, n, i_val in isources:
            if p in idx_map:
                b[idx_map[p]] -= i_val
            if n in idx_map:
                b[idx_map[n]] += i_val

        for i in range(n_vars):
            A[i][i] += 1e-12

        for k, (p, n, v_val) in enumerate(vsources):
            row = n_vars + k
            if p in idx_map:
                i = idx_map[p]
                A[i][row] += 1.0
                A[row][i] += 1.0
            if n in idx_map:
                j = idx_map[n]
                A[j][row] -= 1.0
                A[row][j] -= 1.0
            b[row] = v_val

        for col in range(dim):
            piv = max(range(col, dim), key=lambda r: abs(A[r][col]))
            if abs(A[piv][col]) < 1e-18:
                continue
            if piv != col:
                A[col], A[piv] = A[piv], A[col]
                b[col], b[piv] = b[piv], b[col]
            div = A[col][col]
            for c in range(col, dim):
                A[col][c] /= div
            b[col] /= div
            for r in range(dim):
                if r != col and A[r][col] != 0.0:
                    f = A[r][col]
                    for c in range(col, dim):
                        A[r][c] -= f * A[col][c]
                    b[r] -= f * b[col]

        solved = {"0": 0.0}
        for n, i in idx_map.items():
            solved[n] = round(b[i], 6)
        return solved

    _ir_fallback_cache: dict[str, float] | None = None

    def get_node_series(node_id: str | None) -> list[float]:
        nonlocal _ir_fallback_cache
        if not node_id:
            return []
        nid = node_id.lower()
        if analysis_type == "transient" and nid in tran_nodes:
            return tran_nodes[nid]
        if nid in dc_nodes:
            return [dc_nodes[nid]]
        if _ir_fallback_cache is None:
            _ir_fallback_cache = _solve_ir_fallback_nodes()
        if nid in _ir_fallback_cache:
            return [_ir_fallback_cache[nid]]
        return [0.0]

    evaluate_mcu_electrical_safety(
        ir,
        analysis_type,
        measurements=measurements,
        series=series,
        parsed_values=parsed_values,
    )
    states: dict[str, Any] = {}
    sampled_times = _sample_timeline(tran_times, tran_times) if tran_times else [0.0]

    mcu_tel_map: dict[str, dict] = ir.analysis_settings.get("_mcu_telemetry") or {}
    merged_oled_lines: list[str] = []
    merged_oled_by_addr: dict[int, dict[str, Any]] = {}
    merged_oled_frames: list[dict] = []
    merged_lcd_lines: list[str] = []
    merged_lcd_frames: list[dict] = []
    merged_np_state: dict[str, Any] = {}
    merged_tm1637_by_pins: dict[str, dict[str, Any]] = {}
    merged_tm1637_frames: list[dict[str, Any]] = []
    merged_max7219_by_pins: dict[str, dict[str, Any]] = {}
    merged_max7219_frames: list[dict[str, Any]] = []
    for m_tel in mcu_tel_map.values():
        vd = m_tel.get("virtual_displays") or {}
        if vd.get("oled", {}).get("lines"):
            merged_oled_lines = vd["oled"]["lines"]
        if vd.get("oled", {}).get("frames"):
            merged_oled_frames = vd["oled"]["frames"]
        if isinstance(vd.get("oled", {}).get("by_addr"), dict):
            for addr_k, slot_v in vd["oled"]["by_addr"].items():
                try:
                    merged_oled_by_addr[int(addr_k)] = slot_v
                except (TypeError, ValueError):
                    pass
        if vd.get("lcd", {}).get("lines"):
            merged_lcd_lines = vd["lcd"]["lines"]
        if vd.get("lcd", {}).get("frames"):
            merged_lcd_frames = vd["lcd"]["frames"]
        if m_tel.get("neopixel_state"):
            merged_np_state = m_tel["neopixel_state"]
        if isinstance(m_tel.get("tm1637_state"), dict):
            tm_st = m_tel["tm1637_state"]
            if isinstance(tm_st.get("by_pins"), dict):
                for pk, pv in tm_st["by_pins"].items():
                    merged_tm1637_by_pins[str(pk)] = dict(pv)
            if isinstance(tm_st.get("frames"), list) and tm_st["frames"]:
                merged_tm1637_frames.extend(tm_st["frames"])
        if isinstance(m_tel.get("max7219_state"), dict):
            mx_st = m_tel["max7219_state"]
            if isinstance(mx_st.get("by_pins"), dict):
                for pk, pv in mx_st["by_pins"].items():
                    merged_max7219_by_pins[str(pk)] = dict(pv)
            if isinstance(mx_st.get("frames"), list) and mx_st["frames"]:
                merged_max7219_frames.extend(mx_st["frames"])

    def _eval_text_frames(frames: list[dict], fallback_lines: list[str]) -> list[list[str]]:
        if not sampled_times:
            return [fallback_lines] if fallback_lines else []
        if not frames:
            return [fallback_lines for _ in sampled_times]
        out_tl: list[list[str]] = []
        for t_s in sampled_times:
            t_ms = t_s * 1000.0
            cur_lines = frames[0].get("lines", fallback_lines)
            for fr in frames:
                if float(fr.get("time_ms", 0.0)) <= t_ms + 1e-6:
                    cur_lines = fr.get("lines", cur_lines)
                else:
                    break
            out_tl.append(list(cur_lines))
        return out_tl

    for comp_id, meta in comp_meta.items():
        from mgixlab.components._solver_bridge import normalize_solver_model_id, expand_port_aliases
        model_id = normalize_solver_model_id(meta.get("model_id", ""))
        params = meta.get("parameters", {})
        init_state = meta.get("initial_state", {})
        pnodes = expand_port_aliases(meta.get("model_id", ""), dict(port_nodes.get(comp_id, {})))

        if model_id == "semiconductor.led":
            va = get_node_series(pnodes.get("anode"))
            vc = get_node_series(pnodes.get("cathode"))
            n = max(len(va), len(vc))
            if not va:
                va = [0.0] * n
            if not vc:
                vc = [0.0] * n
            isat = float(params.get("saturation_current", 1e-12))
            n_coeff = float(params.get("emission_coefficient", 1.8))
            vt = 0.02585
            bright_series: list[float] = []
            curr_ma_series: list[float] = []
            vf_series: list[float] = []
            for a_v, c_v in zip(va, vc):
                vf = a_v - c_v
                vf_series.append(vf)
                if vf <= 1.2:
                    i_ma = 0.0
                    b = 0.0
                else:
                    exponent = min(vf / max(n_coeff * vt, 1e-4), 55.0)
                    i_amp = isat * (math.exp(exponent) - 1.0)
                    i_ma = min(max(i_amp * 1000.0, 0.0), 150.0)
                    b_curr = min(1.0, i_ma / 12.0)
                    b_vf = min(1.0, max(0.0, (vf - 1.35) / 0.55))
                    b = 0.0 if (i_ma < 0.02 and vf < 1.45) else max(b_curr, b_vf)
                bright_series.append(b)
                curr_ma_series.append(i_ma)

            if len(tran_times) == len(bright_series) and len(tran_times) >= 2 and tran_times[-1] > tran_times[0]:
                total_dt = tran_times[-1] - tran_times[0]
                b_area = 0.0
                on_dt = 0.0
                i_area = 0.0
                for idx_t in range(1, len(tran_times)):
                    dt_i = max(0.0, tran_times[idx_t] - tran_times[idx_t - 1])
                    b_area += 0.5 * (bright_series[idx_t - 1] + bright_series[idx_t]) * dt_i
                    i_area += 0.5 * (curr_ma_series[idx_t - 1] + curr_ma_series[idx_t]) * dt_i
                    if 0.5 * (bright_series[idx_t - 1] + bright_series[idx_t]) > 0.25:
                        on_dt += dt_i
                avg_b = b_area / total_dt
                duty = on_dt / total_dt
                avg_i_ma = i_area / total_dt
            else:
                avg_b = sum(bright_series) / max(len(bright_series), 1)
                duty = sum(1 for b in bright_series if b > 0.25) / max(len(bright_series), 1)
                avg_i_ma = sum(curr_ma_series) / max(len(curr_ma_series), 1)
            peak_b = max(bright_series) if bright_series else 0.0
            states[comp_id] = {
                "kind": "led",
                "on": peak_b > 0.15,
                "brightness": round(avg_b, 3),
                "peak_brightness": round(peak_b, 3),
                "duty_cycle_pct": round(duty * 100.0, 1),
                "voltage_drop": round(max(vf_series) if vf_series else 0.0, 3),
                "current_ma": round(max(curr_ma_series) if curr_ma_series else 0.0, 2),
                "avg_current_ma": round(avg_i_ma, 2),
                "timeline": _sample_timeline(tran_times, bright_series),
            }

        elif model_id == "actuator.dc_motor":
            port_keys = list(pnodes.keys())
            p_pos = pnodes.get("positive") or pnodes.get("a") or (pnodes[port_keys[0]] if len(port_keys) >= 1 else "0")
            p_neg = pnodes.get("negative") or pnodes.get("b") or (pnodes[port_keys[1]] if len(port_keys) >= 2 else "0")
            vp = get_node_series(p_pos)
            vn = get_node_series(p_neg)
            n = max(len(vp), len(vn))
            if not vp:
                vp = [0.0] * n
            if not vn:
                vn = [0.0] * n

            ra = float(params.get("armature_resistance", params.get("resistance", 12.0)))
            kv = float(params.get("kv", 300.0))
            kt = 60.0 / (2.0 * math.pi * max(kv, 1.0))
            ke = kt
            viscous_b = 1.5e-5
            has_tran_t = len(tran_times) == len(vp) and len(tran_times) >= 2

            va_list = [v1 - v2 for v1, v2 in zip(vp, vn)]
            if has_tran_t and tran_times[-1] > tran_times[0]:
                v_area = sum(
                    0.5 * (va_list[i - 1] + va_list[i]) * max(0.0, tran_times[i] - tran_times[i - 1])
                    for i in range(1, len(va_list))
                )
                avg_va = v_area / (tran_times[-1] - tran_times[0])
            else:
                avg_va = sum(va_list) / max(len(va_list), 1)

            motor_meta = (ir.analysis_settings.get("_motor_nodes") or {}).get(comp_id)
            omega_nd = motor_meta["omega_node"].lower() if motor_meta else ""
            theta_nd = motor_meta["theta_node"].lower() if motor_meta else ""
            ind_nd = motor_meta["inductor_id"].lower() if motor_meta else ""

            if motor_meta and analysis_type == "transient" and omega_nd in tran_nodes and tran_nodes[omega_nd]:
                omega_series = tran_nodes[omega_nd]
                theta_series = tran_nodes.get(theta_nd, [0.0])
                rpm_series = [w * 60.0 / (2.0 * math.pi) for w in omega_series]
                omega_final = omega_series[-1]
                theta_final = theta_series[-1] if theta_series else 0.0
                final_rpm = rpm_series[-1]
                back_emf = ke * omega_final
                ia_series = tran_nodes.get(ind_nd)
                ia_final = ia_series[-1] if ia_series else ((avg_va - back_emf) / max(ra, 0.1))
            elif motor_meta and omega_nd in dc_nodes:
                omega_final = dc_nodes[omega_nd]
                theta_final = dc_nodes.get(theta_nd, 0.0)
                final_rpm = omega_final * 60.0 / (2.0 * math.pi)
                rpm_series = [final_rpm]
                back_emf = ke * omega_final
                ia_final = dc_nodes.get(ind_nd, (avg_va - back_emf) / max(ra, 0.1))
            else:
                rpm_series = []
                omega = 0.0
                theta_final = 0.0
                inertia_j = 2.0e-6
                for idx_m, (v1, v2) in enumerate(zip(vp, vn)):
                    va = v1 - v2
                    if analysis_type == "transient" and len(vp) > 1:
                        dt_m = max(1e-7, tran_times[idx_m] - tran_times[idx_m - 1]) if (has_tran_t and idx_m > 0) else (
                            (tran_times[1] - tran_times[0]) if has_tran_t else 0.005
                        )
                        eb = ke * omega
                        ia = (va - eb) / max(ra, 0.1)
                        torque = kt * ia
                        alpha = (torque - viscous_b * omega) / inertia_j
                        omega += alpha * dt_m
                        theta_final += omega * dt_m
                        rpm_series.append(omega * 60.0 / (2.0 * math.pi))
                    else:
                        omega_ss = (kt * va) / max(ra * viscous_b + kt * ke, 1e-9)
                        rpm_series.append(omega_ss * 60.0 / (2.0 * math.pi))
                final_rpm = rpm_series[-1] if rpm_series else 0.0
                omega_final = final_rpm * 2.0 * math.pi / 60.0
                back_emf = ke * omega_final
                ia_final = (avg_va - back_emf) / max(ra, 0.1)

            torque_mnm = kt * ia_final * 1000.0
            direction = "CW" if final_rpm > 5.0 else ("CCW" if final_rpm < -5.0 else "STOPPED")
            angle_deg = round((theta_final * 180.0 / math.pi) % 360.0, 1)

            states[comp_id] = {
                "kind": "dc_motor",
                "voltage": round(avg_va, 3),
                "current_ma": round(ia_final * 1000.0, 1),
                "rpm": round(final_rpm, 1),
                "angle_deg": angle_deg,
                "torque_mnm": round(torque_mnm, 2),
                "back_emf": round(back_emf, 3),
                "direction": direction,
                "timeline": _sample_timeline(tran_times, rpm_series),
            }

        elif model_id in ("actuator.servo", "actuator.servo_motor"):
            sig_node = next((pnodes.get(k) for k in ("signal", "sig", "pwm", "in") if pnodes.get(k)), None)
            gnd_node = next((pnodes.get(k) for k in ("ground", "gnd", "neg") if pnodes.get(k)), None)
            vsig = get_node_series(sig_node)
            vgnd = get_node_series(gnd_node)
            diff = [v1 - v2 for v1, v2 in zip(vsig, vgnd)] if vsig and vgnd else (vsig or [0.0])
            pulses = _extract_servo_pulses(tran_times, diff)
            angle, pulse_us = _decode_servo_angle(tran_times, diff)
            if not pulses and sig_node:
                mcu_tel = (getattr(ir, "analysis_settings", None) or {}).get("_mcu_telemetry") or {}
                pin_map = (getattr(ir, "analysis_settings", None) or {}).get("_mcu_input_nodes") or {}
                for mcu_id, tel in mcu_tel.items():
                    for srv_info in tel.get("servos") or []:
                        p_id = str(srv_info.get("pin", "")).lower()
                        mcu_pin_node = (
                            (port_map.get(mcu_id, {}).get(p_id) if "port_map" in locals() else None)
                            or pin_map.get(mcu_id, {}).get(p_id)
                        )
                        if p_id and (mcu_pin_node == sig_node or len(mcu_tel) == 1):
                            if "pulse_us" in srv_info:
                                pulse_us = int(srv_info["pulse_us"])
                                angle = _pw_to_angle(pulse_us)
                            elif "angle" in srv_info:
                                angle = max(0, min(180, int(round(float(srv_info["angle"])))))
                                pulse_us = int(round(544 + (angle / 180.0) * (2400 - 544)))
                            break
            if not vsig and "angle" in params:
                angle = max(0, min(180, int(round(float(params["angle"])))))
                pulse_us = int(round(544 + (angle / 180.0) * (2400 - 544)))
            timeline = (
                _decode_servo_timeline(tran_times, diff, sampled_times, angle)
                if vsig
                else [float(angle)] * max(len(sampled_times), 1)
            )
            states[comp_id] = {
                "kind": "servo",
                "angle": angle,
                "pulse_us": pulse_us,
                "timeline": timeline,
            }

        elif model_id in {"audio.buzzer", "actuator.buzzer"}:
            if params.get("manual_buzz") or params.get("override_freq"):
                ov_freq = float(params.get("frequency_hz", 2000.0))
                if params.get("manual_buzz"):
                    states[comp_id] = {
                        "kind": "buzzer",
                        "active": True,
                        "frequency_hz": round(ov_freq, 1),
                        "timeline": [1.0] * max(len(sampled_times), 1),
                    }
                    continue
            port_keys = list(pnodes.keys())
            p_pos = pnodes.get("positive") or pnodes.get("a") or (pnodes[port_keys[0]] if len(port_keys) >= 1 else "0")
            p_neg = pnodes.get("negative") or pnodes.get("b") or (pnodes[port_keys[1]] if len(port_keys) >= 2 else "0")
            vp = get_node_series(p_pos)
            vn = get_node_series(p_neg)
            diff = [abs(v1 - v2) for v1, v2 in zip(vp, vn)] if vp and vn else [0.0]
            peak_v = max(diff) if diff else 0.0
            if len(tran_times) == len(diff) and len(tran_times) >= 2 and tran_times[-1] > tran_times[0]:
                sq_area = sum(
                    0.5 * (diff[i - 1] ** 2 + diff[i] ** 2) * max(0.0, tran_times[i] - tran_times[i - 1])
                    for i in range(1, len(diff))
                )
                rms_v = math.sqrt(sq_area / (tran_times[-1] - tran_times[0]))
            else:
                rms_v = math.sqrt(sum(d * d for d in diff) / max(len(diff), 1))
            freq_hz = _estimate_frequency(tran_times, [v1 - v2 for v1, v2 in zip(vp, vn)]) if analysis_type == "transient" else 0.0
            active_tl = [1.0 if d > 1.5 else 0.0 for d in diff]
            states[comp_id] = {
                "kind": "buzzer",
                "active": peak_v > 1.5,
                "voltage": round(peak_v, 3),
                "rms_voltage": round(rms_v, 3),
                "frequency_hz": freq_hz,
                "timeline": _sample_timeline(tran_times, active_tl),
            }

        elif model_id == "display.oled_ssd1306":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            vscl = get_node_series(pnodes.get("scl"))
            vsda = get_node_series(pnodes.get("sda"))
            cfg_addr = int(params.get("i2c_address", 60))
            addr_slot = merged_oled_by_addr.get(cfg_addr)
            if merged_oled_by_addr:
                active_lines = list(addr_slot["lines"]) if addr_slot else []
                active_gfx = addr_slot.get("gfx", "") if addr_slot else ""
                active_cgfx = addr_slot.get("cgfx", "") if addr_slot else ""
                active_frames = list(addr_slot["frames"]) if addr_slot else []
            else:
                active_lines = merged_oled_lines if cfg_addr == 60 else []
                active_gfx = (merged_oled_frames[-1].get("gfx", "") if merged_oled_frames else "") if cfg_addr == 60 else ""
                active_cgfx = (merged_oled_frames[-1].get("cgfx", "") if merged_oled_frames else "") if cfg_addr == 60 else ""
                active_frames = merged_oled_frames if cfg_addr == 60 else []

            win_start_ms = 0.0
            win_end_ms = float(ir.analysis_settings.get("stop_time", 0.04)) * 1000.0

            if active_frames:
                initial_fr = active_frames[0]
                for fr in active_frames:
                    if float(fr.get("time_ms", 0.0)) <= win_start_ms + 1e-6:
                        initial_fr = fr
                    else:
                        break
                win_frames = [initial_fr]
                for fr in active_frames:
                    t_ms = float(fr.get("time_ms", 0.0))
                    if win_start_ms + 1e-6 < t_ms <= win_end_ms + 1e-6:
                        win_frames.append(fr)
                oled_tl = [
                    {
                        "time_ms": round(float(fr.get("time_ms", 0.0)), 3),
                        "powered": v_sup >= 2.7,
                        "lines": list(fr.get("lines", active_lines)),
                        "gfx": fr.get("gfx", active_gfx),
                        "cgfx": fr.get("cgfx", active_cgfx),
                    }
                    for fr in win_frames
                ]
            else:
                oled_tl = [{"powered": v_sup >= 2.7, "lines": active_lines, "gfx": active_gfx, "cgfx": active_cgfx}]

            states[comp_id] = {
                "kind": "oled_display",
                "powered": v_sup >= 2.7,
                "vcc": round(v_sup, 2),
                "scl_v": round(vscl[-1], 2) if vscl else 0.0,
                "sda_v": round(vsda[-1], 2) if vsda else 0.0,
                "i2c_address": cfg_addr,
                "brightness": float(params.get("brightness", 100)),
                "lines": active_lines,
                "gfx": active_gfx,
                "cgfx": active_cgfx,
                "timeline": oled_tl,
            }

        elif model_id == "display.neopixel_ring_12":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vdin = get_node_series(pnodes.get("din"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            din_v = (vdin[-1] - vgnd[-1]) if (vdin and vgnd) else 0.0
            powered = v_sup >= 3.3
            bright_pct = max(0.0, min(100.0, float(params.get("brightness", 80))))
            b_scale = bright_pct / 100.0
            def_rgb = [
                int(round(int(params.get("red", 0)) * b_scale)),
                int(round(int(params.get("green", 180)) * b_scale)),
                int(round(int(params.get("blue", 255)) * b_scale)),
            ]

            is_daisy_chain = bool(pnodes.get("din")) and not any(
                str(pnodes.get("din")) == str(m_p.get(pin_k))
                for m_cid, m_meta in comp_meta.items()
                if "mcu." in str(m_meta.get("model_id", ""))
                for pin_k, m_p in [(k, m_meta.get("port_nodes", {})) for k in (m_meta.get("port_nodes") or {})]
            )
            px_offset = 12 if is_daisy_chain else 0

            def _norm_px_list(raw_list):
                out = []
                use_offset = px_offset if (isinstance(raw_list, list) and len(raw_list) >= px_offset + 12) else 0
                for idx_p in range(12):
                    src_i = use_offset + idx_p
                    item = raw_list[src_i] if (isinstance(raw_list, list) and src_i < len(raw_list)) else [0, 0, 0]
                    if isinstance(item, dict):
                        r_v, g_v, b_v = int(item.get("r", 0)), int(item.get("g", 0)), int(item.get("b", 0))
                    elif isinstance(item, (list, tuple)) and len(item) >= 3:
                        r_v, g_v, b_v = int(item[0]), int(item[1]), int(item[2])
                    else:
                        r_v, g_v, b_v = 0, 0, 0
                    if not powered or b_scale <= 0.01:
                        r_v, g_v, b_v = 0, 0, 0
                    elif r_v > 0 or g_v > 0 or b_v > 0:
                        r_v = int(round(r_v * b_scale))
                        g_v = int(round(g_v * b_scale))
                        b_v = int(round(b_v * b_scale))
                    out.append({"r": r_v, "g": g_v, "b": b_v, "on": (r_v > 0 or g_v > 0 or b_v > 0)})
                return out

            np_frames = merged_np_state.get("frames") or []
            raw_latest = merged_np_state.get("pixels")
            if raw_latest is None and np_frames:
                raw_latest = np_frames[-1].get("pixels")
            if raw_latest is not None:
                np_pixels = _norm_px_list(raw_latest)
            else:
                standalone_on = powered and din_v > 1.5
                np_pixels = _norm_px_list([def_rgb if standalone_on else [0, 0, 0] for _ in range(12)])

            np_tl = []
            for idx_t, t_s in enumerate(sampled_times):
                if np_frames:
                    t_ms = t_s * 1000.0
                    cur_raw = np_frames[0].get("pixels", raw_latest or [])
                    for fr in np_frames:
                        if float(fr.get("time_ms", 0.0)) <= t_ms + 1e-6:
                            cur_raw = fr.get("pixels", cur_raw)
                        else:
                            break
                    frame_px = _norm_px_list(cur_raw)
                    np_tl.append({"active": powered and any(p["on"] for p in frame_px), "pixels": frame_px})
                else:
                    dv = (vdin[min(len(vdin)-1, int(idx_t * max(1, len(vdin)) / max(1, len(sampled_times))))] - (vgnd[0] if vgnd else 0.0)) if vdin else 0.0
                    act = powered and dv > 1.5
                    frame_px = _norm_px_list([def_rgb if act else [0, 0, 0] for _ in range(12)])
                    np_tl.append({"active": act, "pixels": frame_px})

            any_lit = powered and any(p["on"] for p in np_pixels)
            states[comp_id] = {
                "kind": "neopixel_ring",
                "powered": powered,
                "active": any_lit,
                "lit_count": sum(1 for p in np_pixels if p["on"]),
                "vcc": round(v_sup, 2),
                "red": int(params.get("red", 0)),
                "green": int(params.get("green", 180)),
                "blue": int(params.get("blue", 255)),
                "pixels": np_pixels,
                "brightness": bright_pct,
                "timeline": np_tl,
            }

        elif model_id == "display.rgb_led":
            vk = get_node_series(pnodes.get("cathode"))
            def ch_pct(p_name, vf_min, vf_span):
                vs = get_node_series(pnodes.get(p_name))
                if not vs:
                    return 0.0
                n_s = len(vs)
                total = 0.0
                for idx_s in range(n_s):
                    kv = vk[min(idx_s, len(vk) - 1)] if vk else 0.0
                    vf = vs[idx_s] - kv
                    total += min(100.0, max(0.0, (vf - vf_min) / vf_span * 100.0))
                return round(total / max(n_s, 1), 1)
            rp, gp, bp = ch_pct("red", 1.45, 0.55), ch_pct("green", 1.85, 0.65), ch_pct("blue", 1.85, 0.65)
            def ch_series(p_name, vf_min, vf_span):
                vs_l = get_node_series(pnodes.get(p_name))
                if not vs_l:
                    return [0.0] * max(len(tran_times), 1)
                return [
                    round(min(100.0, max(0.0, (vs_l[i] - (vk[min(i, len(vk) - 1)] if vk else 0.0) - vf_min) / vf_span * 100.0)), 1)
                    for i in range(len(vs_l))
                ]
            r_tl = _sample_timeline(tran_times, ch_series("red", 1.45, 0.55)) if tran_times else [rp]
            g_tl = _sample_timeline(tran_times, ch_series("green", 1.85, 0.65)) if tran_times else [gp]
            b_tl = _sample_timeline(tran_times, ch_series("blue", 1.85, 0.65)) if tran_times else [bp]
            states[comp_id] = {
                "kind": "rgb_led",
                "on": max(rp, gp, bp) > 10.0,
                "red_pct": rp,
                "green_pct": gp,
                "blue_pct": bp,
                "timeline": [{"r": r_tl[i], "g": g_tl[i], "b": b_tl[i]} for i in range(len(r_tl))],
            }

        elif model_id == "display.tm1637":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            powered = v_sup >= 2.7
            n_clk = pnodes.get("clk")
            n_dio = pnodes.get("dio")

            norm_by_pins = {str(k).upper(): v for k, v in merged_tm1637_by_pins.items()}
            matched_slot = None
            matched_frames = []
            for m_cid, m_meta in comp_meta.items():
                if "mcu." not in str(m_meta.get("model_id", "")):
                    continue
                mp = m_meta.get("port_nodes") or {}
                clk_pins = [str(k).upper() for k, v in mp.items() if n_clk and v == n_clk]
                dio_pins = [str(k).upper() for k, v in mp.items() if n_dio and v == n_dio]
                for cp in clk_pins:
                    for dp in dio_pins:
                        k_pair = f"{cp}:{dp}"
                        if k_pair in norm_by_pins:
                            matched_slot = norm_by_pins[k_pair]
                        for fr in merged_tm1637_frames:
                            if str(fr.get("clk_pin", "")).upper() == cp and str(fr.get("dio_pin", "")).upper() == dp:
                                matched_frames.append(fr)

            if matched_slot is None and merged_tm1637_by_pins:
                matched_slot = next(iter(merged_tm1637_by_pins.values()))
            if not matched_frames and merged_tm1637_frames:
                matched_frames = list(merged_tm1637_frames)

            cur_segs = list((matched_slot or {}).get("segments") or [0, 0, 0, 0])
            cur_colon = bool((matched_slot or {}).get("colon", False))
            cur_bright = int((matched_slot or {}).get("brightness", 7))
            disp_on = powered and bool((matched_slot or {}).get("on", True))

            tm_tl = []
            for t_s in sampled_times:
                t_ms = t_s * 1000.0
                s_now, c_now, b_now, o_now = cur_segs, cur_colon, cur_bright, disp_on
                if matched_frames:
                    fr_pick = matched_frames[0]
                    for fr in matched_frames:
                        if float(fr.get("time_ms", 0.0)) <= t_ms + 1e-6:
                            fr_pick = fr
                        else:
                            break
                    s_now = list(fr_pick.get("segments") or s_now)
                    c_now = bool(fr_pick.get("colon", c_now))
                    b_now = int(fr_pick.get("brightness", b_now))
                    o_now = powered and bool(fr_pick.get("on", True))
                tm_tl.append({
                    "powered": powered,
                    "on": o_now,
                    "segments": s_now,
                    "colon": c_now,
                    "brightness": b_now,
                })

            states[comp_id] = {
                "kind": "tm1637",
                "powered": powered,
                "on": disp_on,
                "vcc": round(v_sup, 2),
                "segments": cur_segs,
                "colon": cur_colon,
                "brightness": cur_bright,
                "timeline": tm_tl,
            }

        elif model_id == "display.max7219_matrix":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            wired_pwr = bool(pnodes.get("vcc") and pnodes.get("gnd") and pnodes.get("vcc") != pnodes.get("gnd"))
            powered = (v_sup >= 2.5) or wired_pwr
            n_din, n_cs, n_clk = pnodes.get("din"), pnodes.get("cs"), pnodes.get("clk")

            norm_by_pins = {str(k).upper(): v for k, v in merged_max7219_by_pins.items()}
            matched_slot = None
            matched_frames = []
            for m_meta in comp_meta.values():
                if "mcu." not in str(m_meta.get("model_id", "")):
                    continue
                mp = m_meta.get("port_nodes") or {}
                din_pins = [str(k).upper() for k, v in mp.items() if n_din and v == n_din]
                cs_pins = [str(k).upper() for k, v in mp.items() if n_cs and v == n_cs]
                clk_pins = [str(k).upper() for k, v in mp.items() if n_clk and v == n_clk]
                for dp in din_pins:
                    for sp in cs_pins:
                        for cp in clk_pins:
                            k_tri = f"{dp}:{sp}:{cp}"
                            if k_tri in norm_by_pins:
                                matched_slot = norm_by_pins[k_tri]
                            for fr in merged_max7219_frames:
                                if (
                                    str(fr.get("din_pin", "")).upper() == dp
                                    and str(fr.get("cs_pin", "")).upper() == sp
                                    and str(fr.get("clk_pin", "")).upper() == cp
                                ):
                                    matched_frames.append(fr)

            if matched_slot is None and norm_by_pins:
                matched_slot = norm_by_pins.get("RAW:RAW:RAW") or next(iter(norm_by_pins.values()))
            if not matched_frames and merged_max7219_frames:
                matched_frames = [
                    fr for fr in merged_max7219_frames
                    if str(fr.get("din_pin", "")).upper() == "RAW"
                ] or list(merged_max7219_frames)

            if matched_slot is None and merged_max7219_by_pins:
                matched_slot = next(iter(merged_max7219_by_pins.values()))
            if not matched_frames and merged_max7219_frames:
                matched_frames = list(merged_max7219_frames)

            cur_rows = list((matched_slot or {}).get("rows") or [0] * 8)
            cur_int = int((matched_slot or {}).get("intensity", 8))
            cur_test = bool((matched_slot or {}).get("display_test", False))
            disp_on = powered and bool((matched_slot or {}).get("on", True))

            mx_tl = []
            for t_s in sampled_times:
                t_ms = t_s * 1000.0
                r_now, i_now, dt_now, o_now = cur_rows, cur_int, cur_test, disp_on
                if matched_frames:
                    fr_pick = matched_frames[0]
                    for fr in matched_frames:
                        if float(fr.get("time_ms", 0.0)) <= t_ms + 1e-6:
                            fr_pick = fr
                        else:
                            break
                    r_now = list(fr_pick.get("rows") or r_now)
                    i_now = int(fr_pick.get("intensity", i_now))
                    dt_now = bool(fr_pick.get("display_test", dt_now))
                    o_now = powered and bool(fr_pick.get("on", True))
                mx_tl.append({
                    "powered": powered,
                    "on": o_now,
                    "rows": r_now,
                    "intensity": i_now,
                    "display_test": dt_now,
                })

            states[comp_id] = {
                "kind": "max7219_matrix",
                "powered": powered,
                "on": disp_on,
                "status": "Powered (Active)" if disp_on else ("Powered (Standby)" if powered else "Unpowered"),
                "vcc": round(v_sup if v_sup >= 2.5 else (5.0 if powered else 0.0), 2),
                "rows": cur_rows,
                "intensity": cur_int,
                "display_test": cur_test,
                "timeline": mx_tl,
            }

        elif model_id == "display.seven_segment":
            vcom_s = get_node_series(pnodes.get("com")) or get_node_series(pnodes.get("com_top"))
            if "common_anode" in params:
                com_is_anode = bool(int(params.get("common_anode", 0)))
            else:
                com_is_anode = bool(vcom_s and max(vcom_s) > 2.5)
            seg_keys = ("a", "b", "c", "d", "e", "f", "g", "dp")
            seg_series = {k: get_node_series(pnodes.get(f"d{k}" if k != "dp" else "dp")) for k in seg_keys}
            n_pts = max([len(s) for s in seg_series.values() if s] + [1])

            _DIGIT_DECODE = {
                (1, 1, 1, 1, 1, 1, 0): "0",
                (0, 1, 1, 0, 0, 0, 0): "1",
                (1, 1, 0, 1, 1, 0, 1): "2",
                (1, 1, 1, 1, 0, 0, 1): "3",
                (0, 1, 1, 0, 0, 1, 1): "4",
                (1, 0, 1, 1, 0, 1, 1): "5",
                (1, 0, 1, 1, 1, 1, 1): "6",
                (1, 1, 1, 0, 0, 0, 0): "7",
                (1, 1, 1, 1, 1, 1, 1): "8",
                (1, 1, 1, 1, 0, 1, 1): "9",
                (1, 1, 1, 0, 1, 1, 1): "A",
                (0, 0, 1, 1, 1, 1, 1): "b",
                (1, 0, 0, 1, 1, 1, 0): "C",
                (0, 1, 1, 1, 1, 0, 1): "d",
                (1, 0, 0, 1, 1, 1, 1): "E",
                (1, 0, 0, 0, 1, 1, 1): "F",
                (0, 0, 0, 0, 0, 0, 1): "-",
            }

            def _decode_digit(segs_dict: dict[str, bool]) -> str:
                key = tuple(1 if segs_dict.get(k) else 0 for k in ("a", "b", "c", "d", "e", "f", "g"))
                return _DIGIT_DECODE.get(key, "")

            def seg_on_at(k: str, idx: int) -> bool:
                s = seg_series.get(k) or []
                if not s:
                    return False
                v_pin = s[min(idx, len(s) - 1)]
                if com_is_anode:
                    v_c = vcom_s[min(idx, len(vcom_s) - 1)] if vcom_s else 3.3
                    return (v_c - v_pin) > 1.6
                return v_pin > 1.8

            full_tl = []
            for idx in range(n_pts):
                segs_now = {k: seg_on_at(k, idx) for k in seg_keys}
                full_tl.append({"segments": segs_now, "digit": _decode_digit(segs_now)})
            sampled_seg_tl = _sample_timeline(tran_times, list(range(n_pts))) if tran_times else [0]
            tl_frames = [full_tl[min(int(round(i)), len(full_tl) - 1)] for i in sampled_seg_tl]
            last_segs = full_tl[-1]["segments"] if full_tl else {k: False for k in seg_keys}
            states[comp_id] = {
                "kind": "seven_segment",
                "common_anode": com_is_anode,
                "digit": _decode_digit(last_segs),
                "segments": last_segs,
                "timeline": tl_frames,
            }

        elif model_id in {"display.lcd_character", "display.lcd_16x2"}:
            pnodes_lc = {str(k).lower(): v for k, v in pnodes.items()}
            def _pnode(*aliases: str):
                for a in aliases:
                    if pnodes_lc.get(a):
                        return pnodes_lc[a]
                return None

            n_vcc = _pnode("vcc", "vdd", "5v", "+5v", "power")
            n_gnd = _pnode("gnd", "vss", "ground")
            n_vo = _pnode("vo", "v0", "vee", "contrast")
            n_la = _pnode("led_a", "led+", "leda", "bla", "a", "anode", "backlight_a", "led_anode")
            n_lk = _pnode("led_k", "led-", "ledk", "blk", "k", "cathode", "backlight_k", "led_cathode")

            vvcc = get_node_series(n_vcc)
            vgnd = get_node_series(n_gnd)
            vcc_val = vvcc[-1] if vvcc else 0.0
            gnd_val = vgnd[-1] if vgnd else 0.0
            v_sup = vcc_val - gnd_val
            powered = v_sup >= 2.7

            is_i2c = bool(_pnode("sda", "scl")) and not (n_la or n_lk)
            if is_i2c:
                bl_brightness = 1.0 if powered else 0.0
                bl_ma = 20.0 if powered else 0.0
                contrast = 1.0 if powered else 0.0
                vo_val = 0.5 if powered else 0.0
            else:
                vla = get_node_series(n_la)
                vlk = get_node_series(n_lk)
                vvo = get_node_series(n_vo)

                def _bl_at(idx: int) -> tuple[float, float]:
                    if not (n_la or n_lk):
                        return (1.0, 20.0) if powered else (0.0, 0.0)
                    la_i = vla[min(idx, len(vla) - 1)] if vla else 0.0
                    lk_i = vlk[min(idx, len(vlk) - 1)] if vlk else 0.0
                    v_bl = la_i - lk_i
                    if v_bl <= 1.8:
                        return 0.0, 0.0
                    br = round(max(0.65, min(1.0, 0.65 + (v_bl - 2.4) * 0.35)), 3)
                    ma = round(max(1.0, (v_bl - 2.4) * 10.0), 1)
                    return br, ma

                def _contrast_at(idx: int) -> tuple[float, float]:
                    vcc_i = vvcc[min(idx, len(vvcc) - 1)] if vvcc else vcc_val
                    gnd_i = vgnd[min(idx, len(vgnd) - 1)] if vgnd else gnd_val
                    vo_i = vvo[min(idx, len(vvo) - 1)] if vvo else vcc_i
                    sup_i = vcc_i - gnd_i
                    if sup_i < 2.7:
                        return 0.0, vo_i
                    c_val = round(max(0.0, min(1.0, ((vcc_i - vo_i) - 0.5) / 2.2)), 3)
                    return c_val, vo_i

                bl_brightness, bl_ma = _bl_at(max(len(vla), len(vlk)) - 1)
                contrast, vo_val = _contrast_at(max(len(vvo), len(vvcc)) - 1)

            active_lines = merged_lcd_lines if powered else ["", ""]
            lines_tl = _eval_text_frames(merged_lcd_frames, active_lines)
            lcd_tl = []
            for idx_t, ln in enumerate(lines_tl):
                if is_i2c:
                    br_t, c_t = bl_brightness, contrast
                else:
                    src_idx = int(idx_t * max(1, len(vla), len(vvo)) / max(1, len(lines_tl)))
                    br_t, _ = _bl_at(src_idx)
                    c_t, _ = _contrast_at(src_idx)
                lcd_tl.append({
                    "backlight": br_t > 0.08,
                    "backlight_brightness": br_t,
                    "contrast": c_t,
                    "lines": ln if powered else ["", ""],
                })

            states[comp_id] = {
                "kind": "lcd_character",
                "powered": powered,
                "backlight": bl_brightness > 0.08,
                "backlight_brightness": bl_brightness,
                "backlight_ma": bl_ma,
                "contrast": contrast,
                "vo_v": round(vo_val, 2),
                "lines": active_lines,
                "timeline": lcd_tl,
            }

        elif model_id == "sensor.ultrasonic_hcsr04":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vecho = get_node_series(pnodes.get("echo"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            dist = float(params.get("distance_cm", 25.0))
            states[comp_id] = {
                "kind": "ultrasonic",
                "powered": v_sup >= 4.0,
                "distance_cm": round(dist, 1),
                "echo_ms": round((2.0 * dist) / 34.3, 3),
                "echo_v": round(vecho[-1], 2) if vecho else 0.0,
            }

        elif model_id == "sensor.pir_hcsr501":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vout = get_node_series(pnodes.get("out"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            out_v = (vout[-1] - vgnd[-1]) if (vout and vgnd) else 0.0
            states[comp_id] = {
                "kind": "pir_sensor",
                "powered": v_sup >= 4.0,
                "motion": out_v > 1.5,
                "out_v": round(out_v, 2),
            }

        elif model_id == "sensor.dht22":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "dht22",
                "powered": v_sup >= 3.0,
                "temperature_c": float(params.get("temperature_c", 24.5)),
                "humidity_pct": float(params.get("humidity_pct", 55.0)),
            }

        elif model_id == "sensor.mpu6050":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vint = get_node_series(pnodes.get("int"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "imu_sensor",
                "powered": v_sup >= 2.3,
                "accel_z_g": float(params.get("accel_z_g", 1.0)),
                "int_active": ((vint[-1] - vgnd[-1]) > 1.5) if (vint and vgnd) else False,
            }

        elif model_id == "sensor.soil_moisture":
            vao = get_node_series(pnodes.get("aout"))
            vdo = get_node_series(pnodes.get("dout"))
            states[comp_id] = {
                "kind": "soil_moisture",
                "moisture_pct": float(params.get("moisture_pct", 45.0)),
                "aout_v": round(vao[-1], 2) if vao else 0.0,
                "dry_alarm": (vdo[-1] > 1.8) if vdo else False,
            }

        elif model_id == "sensor.gas_mq2":
            vao = get_node_series(pnodes.get("ao") or pnodes.get("aout"))
            vdo = get_node_series(pnodes.get("do") or pnodes.get("dout"))
            states[comp_id] = {
                "kind": "gas_sensor",
                "gas_ppm": float(params.get("gas_ppm", 120.0)),
                "aout_v": round(vao[-1], 2) if vao else 0.0,
                "alarm": (vdo[-1] > 1.8) if vdo else False,
            }

        elif model_id == "sensor.flex":
            vp1 = get_node_series(pnodes.get("p1"))
            vp2 = get_node_series(pnodes.get("p2"))
            vd = ((vp1[-1] - vp2[-1]) if (vp1 and vp2) else 0.0)
            angle = max(0.0, min(90.0, float(params.get("bend_angle_deg", 0.0))))
            r_flat = float(params.get("flat_resistance", 25000.0))
            r_bent = float(params.get("bent_resistance", 100000.0))
            r_eff = r_flat + (r_bent - r_flat) * (angle / 90.0)
            states[comp_id] = {
                "kind": "flex_sensor",
                "bend_angle_deg": angle,
                "resistance_ohm": round(r_eff, 1),
                "voltage": round(vd, 3),
            }

        elif model_id == "sensor.force_fsr":
            vp1 = get_node_series(pnodes.get("p1"))
            vp2 = get_node_series(pnodes.get("p2"))
            vd = ((vp1[-1] - vp2[-1]) if (vp1 and vp2) else 0.0)
            force = max(0.0, float(params.get("force_n", 0.0)))
            r_idle = float(params.get("no_load_resistance", 1000000.0))
            r_eff = r_idle if force <= 0.01 else max(150.0, min(r_idle, 4500.0 / force))
            states[comp_id] = {
                "kind": "fsr_sensor",
                "force_n": force,
                "resistance_ohm": round(r_eff, 1),
                "voltage": round(vd, 3),
            }

        elif model_id == "sensor.ir_receiver":
            vout = get_node_series(pnodes.get("out"))
            vgnd = get_node_series(pnodes.get("gnd"))
            out_v = (vout[-1] - vgnd[-1]) if (vout and vgnd) else 0.0
            states[comp_id] = {
                "kind": "ir_receiver",
                "receiving": float(params.get("ir_signal", 0)) > 0.5,
                "out_v": round(out_v, 2),
                "nec_code": int(params.get("nec_code", 162)),
            }

        elif model_id == "switch.rotary_encoder":
            vclk = get_node_series(pnodes.get("clk"))
            vdt = get_node_series(pnodes.get("dt"))
            vsw = get_node_series(pnodes.get("sw"))
            states[comp_id] = {
                "kind": "rotary_encoder",
                "step_position": int(round(float(init_state.get("step_position", params.get("step_position", 0))))),
                "clk_v": round(vclk[-1], 2) if vclk else 0.0,
                "dt_v": round(vdt[-1], 2) if vdt else 0.0,
                "pressed": (vsw[-1] < 1.0) if vsw else False,
            }

        elif model_id == "switch.keypad_4x4":
            ar = int(round(float(init_state.get("active_row", params.get("active_row", 0)))))
            ac = int(round(float(init_state.get("active_col", params.get("active_col", 0)))))
            states[comp_id] = {
                "kind": "keypad",
                "active_row": ar,
                "active_col": ac,
                "pressed": (1 <= ar <= 4 and 1 <= ac <= 4),
            }

        elif model_id == "switch.dip_4":
            states[comp_id] = {
                "kind": "dip_switch",
                "channels": [int(bool(init_state.get(f"sw{i}", float(params.get(f"sw{i}", 0)) > 0.5))) for i in range(1, 5)],
            }

        elif model_id in {"actuator.relay_5v", "switch.relay_5v"}:
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vin = get_node_series(pnodes.get("in"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            v_in = (vin[-1] - vgnd[-1]) if (vin and vgnd) else 0.0
            act_hi = (not bool(params.get("active_low", False))) and (float(params.get("active_high", 1)) > 0.5)
            manual_ov = init_state.get("energized", params.get("manual_energized"))
            if manual_ov is True or manual_ov is False:
                energized = bool(manual_ov)
            else:
                energized = (v_sup >= 3.5) and (v_in >= 2.0 if act_hi else v_in <= 1.2)
            states[comp_id] = {
                "kind": "relay",
                "vcc": round(v_sup, 2),
                "energized": energized,
                "contact": "NO" if energized else "NC",
            }

        elif model_id == "actuator.solenoid":
            vp1 = get_node_series(pnodes.get("p1"))
            vp2 = get_node_series(pnodes.get("p2"))
            v_coil = (vp1[-1] - vp2[-1]) if (vp1 and vp2) else 0.0
            r_coil = max(0.1, float(params.get("coil_resistance", 12.0)))
            curr = v_coil / r_coil
            kf = float(params.get("force_constant", 4.5))
            force = abs(curr) * kf
            max_s = float(params.get("max_stroke_mm", 10.0))
            stroke = min(max_s, force * 1.2)
            states[comp_id] = {
                "kind": "solenoid",
                "current_a": round(curr, 3),
                "force_n": round(force, 2),
                "stroke_mm": round(stroke, 2),
                "energized": abs(curr) > 0.1,
            }

        elif model_id == "driver.l298n_module":
            vo1 = get_node_series(pnodes.get("out1"))
            vo2 = get_node_series(pnodes.get("out2"))
            vo3 = get_node_series(pnodes.get("out3"))
            vo4 = get_node_series(pnodes.get("out4"))
            va = ((vo1[-1] - vo2[-1]) if (vo1 and vo2) else 0.0)
            vb = ((vo3[-1] - vo4[-1]) if (vo3 and vo4) else 0.0)
            states[comp_id] = {
                "kind": "hbridge_driver",
                "ch_a_v": round(va, 2),
                "ch_b_v": round(vb, 2),
            }

        elif model_id == "source.battery_9v":
            vp = get_node_series(pnodes.get("positive"))
            vn = get_node_series(pnodes.get("negative"))
            vt = ((vp[-1] - vn[-1]) if (vp and vn) else 0.0)
            voc = float(params.get("voltage", 9.0))
            rint = max(0.05, float(params.get("internal_resistance", 1.5)))
            states[comp_id] = {
                "kind": "battery",
                "terminal_v": round(vt, 3),
                "current_ma": round(((voc - vt) / rint) * 1000.0, 1),
            }

        elif model_id == "source.solar_panel":
            vp = get_node_series(pnodes.get("positive"))
            vn = get_node_series(pnodes.get("negative"))
            vt = ((vp[-1] - vn[-1]) if (vp and vn) else 0.0)
            states[comp_id] = {
                "kind": "solar_panel",
                "irradiance_wm2": float(params.get("irradiance_wm2", 800.0)),
                "terminal_v": round(vt, 3),
            }

        elif model_id == "switch.push_button_no":
            states[comp_id] = {
                "kind": "switch",
                "pressed": bool(init_state.get("pressed", False)),
            }

        elif model_id in {"actuator.stepper", "actuator.stepper_motor"}:
            va1 = get_node_series(pnodes.get("a1") or pnodes.get("coil_a1") or pnodes.get("in1"))
            va2 = get_node_series(pnodes.get("a2") or pnodes.get("coil_a2") or pnodes.get("in2"))
            vb1 = get_node_series(pnodes.get("b1") or pnodes.get("coil_b1") or pnodes.get("in3"))
            vb2 = get_node_series(pnodes.get("b2") or pnodes.get("coil_b2") or pnodes.get("in4"))
            va_s = [x - y for x, y in zip(va1, va2)] if (va1 and va2) else (va1 or [0.0])
            vb_s = [x - y for x, y in zip(vb1, vb2)] if (vb1 and vb2) else (vb1 or [0.0])
            va = va_s[-1] if va_s else 0.0
            vb = vb_s[-1] if vb_s else 0.0
            v_peak = max([abs(v) for v in va_s] + [abs(v) for v in vb_s] + [0.0])
            energized = v_peak > 1.2
            step_angle = float(params.get("step_angle", params.get("step_angle_deg", 1.8)))
            r_coil = max(0.5, float(params.get("coil_resistance", 10.0)))
            i_ma = round((v_peak / r_coil) * 1000.0, 1) if energized else 0.0
            # Scale RPM dynamically with coil drive voltage & commutation speed (15 RPM @ 5V nominal)
            f_comm = max(
                _estimate_frequency(tran_times, va_s) if analysis_type == "transient" else 0.0,
                _estimate_frequency(tran_times, vb_s) if analysis_type == "transient" else 0.0,
            )
            volt_scale = max(0.3, v_peak / 5.0)
            if energized:
                base_rpm = (f_comm * 4.0 * (step_angle / 360.0) * 60.0) if f_comm > 0.5 else float(params.get("rpm", 18.0))
                dir_sign = -1.0 if vb < -0.5 else 1.0
                rpm = dir_sign * min(360.0, max(18.0, base_rpm * volt_scale))
            else:
                rpm = 0.0
            angle = round((math.degrees(math.atan2(vb, va)) % 360.0), 1) if energized else float(params.get("angle", 0.0))
            states[comp_id] = {
                "kind": "stepper_motor",
                "energized": energized,
                "active": energized,
                "coil_a": abs(va) > 1.2,
                "coil_b": abs(vb) > 1.2,
                "current_ma": i_ma,
                "rpm": round(rpm, 1),
                "angle": angle,
                "step_angle_deg": step_angle,
                "coil_a_v": round(va, 2),
                "coil_b_v": round(vb, 2),
            }

        elif model_id in {
            "sensor.analog", "sensor.ldr", "sensor.light",
            "sensor.ntc_thermistor", "sensor.photodiode", "sensor.temperature",
        }:
            port_keys = list(pnodes.keys())
            p1 = pnodes.get("out") or pnodes.get("aout") or pnodes.get("signal") or pnodes.get("a") or pnodes.get("p1") or (pnodes[port_keys[0]] if len(port_keys) >= 1 else "0")
            p2 = pnodes.get("gnd") or pnodes.get("b") or pnodes.get("p2") or (pnodes[port_keys[1]] if len(port_keys) >= 2 else "0")
            v1 = get_node_series(p1)
            v2 = get_node_series(p2)
            vd = ((v1[-1] - v2[-1]) if (v1 and v2) else (v1[-1] if v1 else 0.0))
            entry = {
                "kind": model_id.split(".", 1)[1],
                "voltage": round(vd, 3),
                "active": abs(vd) > 0.05,
            }
            if "resistance" in params:
                entry["resistance_ohm"] = round(float(params["resistance"]), 1)
            if "temperature_c" in params or "temperature" in model_id or "thermistor" in model_id:
                entry["temperature_c"] = float(params.get("temperature_c", 25.0))
            if "lux" in params or "light" in model_id or "ldr" in model_id:
                entry["lux"] = float(params.get("lux", 350.0))
            states[comp_id] = entry

        elif model_id in {"switch.slide", "switch.spdt", "switch.spst"}:
            closed = bool(init_state.get("closed", float(params.get("closed", params.get("position", 0))) > 0.5))
            states[comp_id] = {
                "kind": "switch",
                "closed": closed,
                "pressed": closed,
                "position": int(round(float(params.get("position", 1 if closed else 0)))),
            }

        elif model_id == "instrument.voltmeter":
            vp = get_node_series(pnodes.get("positive") or pnodes.get("a"))
            vn = get_node_series(pnodes.get("negative") or pnodes.get("b"))
            v_val = ((vp[-1] - vn[-1]) if (vp and vn) else (vp[-1] if vp else 0.0))
            states[comp_id] = {
                "kind": "voltmeter",
                "voltage": round(v_val, 3),
            }

        elif model_id == "instrument.ammeter":
            vp = get_node_series(pnodes.get("positive") or pnodes.get("a"))
            vn = get_node_series(pnodes.get("negative") or pnodes.get("b"))
            i_val = (((vp[-1] - vn[-1]) / 1e-3) if (vp and vn) else 0.0)
            states[comp_id] = {
                "kind": "ammeter",
                "current_a": round(i_val, 4),
                "current_ma": round(i_val * 1000.0, 2),
            }

        elif model_id == "source.current_ideal":
            vp = get_node_series(pnodes.get("positive") or pnodes.get("a"))
            vn = get_node_series(pnodes.get("negative") or pnodes.get("b"))
            vt = ((vp[-1] - vn[-1]) if (vp and vn) else 0.0)
            i_nom = float(params.get("current", 0.01))
            states[comp_id] = {
                "kind": "current_source",
                "current_a": round(i_nom, 6),
                "current_ma": round(i_nom * 1000.0, 3),
                "voltage": round(vt, 3),
            }

        elif model_id == "mcu.esp32_c3_supermini":
            v5 = get_node_series(pnodes.get("5v"))
            v3 = get_node_series(pnodes.get("3v3"))
            vg = get_node_series(pnodes.get("gnd"))
            g = vg[-1] if vg else 0.0
            rail_5 = (v5[-1] - g) if v5 else 0.0
            rail_3 = (v3[-1] - g) if v3 else 0.0
            states[comp_id] = {
                "kind": "mcu_breakout",
                "powered": (rail_5 >= 3.8) or (rail_3 >= 2.7),
                "v_5v": round(rail_5, 2),
                "v_3v3": round(rail_3, 2),
            }

        elif model_id == "display.tft_st7735":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vblk = get_node_series(pnodes.get("blk"))
            g = vgnd[-1] if vgnd else 0.0
            v_sup = (vvcc[-1] - g) if vvcc else 0.0
            bl_param = int(round(float(params.get("backlight", 1)))) == 1
            bl_pin_on = ((vblk[-1] - g) >= 1.5) if vblk else True
            states[comp_id] = {
                "kind": "tft_display",
                "powered": v_sup >= 2.5,
                "backlight": bool(bl_param and bl_pin_on and v_sup >= 2.5),
                "vcc": round(v_sup, 2),
                "test_pattern": int(round(float(params.get("test_pattern", 1)))) == 1,
            }

        elif model_id == "actuator.bldc_motor":
            vu = get_node_series(pnodes.get("u"))
            vv = get_node_series(pnodes.get("v"))
            vw = get_node_series(pnodes.get("w"))
            u_v = vu[-1] if vu else 0.0
            v_v = vv[-1] if vv else 0.0
            w_v = vw[-1] if vw else 0.0
            v_ll = max(abs(u_v - v_v), abs(v_v - w_v), abs(w_v - u_v))
            kv = max(10.0, float(params.get("kv", 1000.0)))
            preview_rpm = float(params.get("preview_rpm", 0.0))
            rpm = preview_rpm if abs(preview_rpm) > 0.5 else (v_ll * kv * 0.25 if v_ll > 0.5 else 0.0)
            states[comp_id] = {
                "kind": "bldc_motor",
                "v_ll": round(v_ll, 2),
                "energized": v_ll > 0.5,
                "rpm": round(rpm, 0),
            }

        elif model_id == "robotics.wheel":
            rpm = float(params.get("speed_rpm", 0.0))
            direction = -1 if float(params.get("direction", 1)) < 0 else 1
            states[comp_id] = {
                "kind": "wheel",
                "rpm": round(abs(rpm) * direction, 1),
                "diameter_mm": float(params.get("diameter_mm", 65.0)),
            }

        elif model_id == "driver.tb6612fng":
            vvcc = get_node_series(pnodes.get("vcc"))
            vvm = get_node_series(pnodes.get("vm"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vstby = get_node_series(pnodes.get("stby"))
            vao1 = get_node_series(pnodes.get("ao1"))
            vao2 = get_node_series(pnodes.get("ao2"))
            vbo1 = get_node_series(pnodes.get("bo1"))
            vbo2 = get_node_series(pnodes.get("bo2"))
            g = vgnd[-1] if vgnd else 0.0
            stby_hi = ((vstby[-1] - g) if vstby else 0.0) > 1.4
            va = ((vao1[-1] - vao2[-1]) if (vao1 and vao2) else 0.0)
            vb = ((vbo1[-1] - vbo2[-1]) if (vbo1 and vbo2) else 0.0)
            states[comp_id] = {
                "kind": "hbridge_driver",
                "vcc": round((vvcc[-1] - g) if vvcc else 0.0, 2),
                "vm": round((vvm[-1] - g) if vvm else 0.0, 2),
                "standby": not stby_hi,
                "out_a_v": round(va, 2),
                "out_b_v": round(vb, 2),
            }

        elif model_id == "sensor.vl53l0x":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            dist_mm = float(params.get("distance_mm", 250.0))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "tof_sensor",
                "powered": v_sup >= 2.6,
                "vcc": round(v_sup, 2),
                "distance_mm": round(dist_mm, 1),
            }

        elif model_id == "sensor.gy271_compass":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            hdg = float(params.get("heading_deg", 0.0)) % 360.0
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "compass_sensor",
                "powered": v_sup >= 2.2,
                "vcc": round(v_sup, 2),
                "heading_deg": round(hdg, 1),
            }

        elif model_id == "source.lipo_3s":
            vp = get_node_series(pnodes.get("positive") or pnodes.get("pos"))
            vn = get_node_series(pnodes.get("negative") or pnodes.get("neg"))
            vt = (vp[-1] - vn[-1]) if (vp and vn) else float(params.get("voltage", 11.1))
            states[comp_id] = {
                "kind": "battery",
                "voltage": round(vt, 2),
                "nominal_voltage": float(params.get("voltage", 11.1)),
                "capacity_mah": float(params.get("capacity_mah", 2200.0)),
            }

        elif model_id == "power.lm2596_buck":
            vip = get_node_series(pnodes.get("in_pos"))
            vin = get_node_series(pnodes.get("in_neg"))
            vop = get_node_series(pnodes.get("out_pos"))
            von = get_node_series(pnodes.get("out_neg"))
            v_in = (vip[-1] - vin[-1]) if (vip and vin) else 0.0
            v_out = (vop[-1] - von[-1]) if (vop and von) else 0.0
            states[comp_id] = {
                "kind": "regulator",
                "v_in": round(v_in, 2),
                "v_out": round(v_out, 2),
                "vout_target": float(params.get("vout_target", 5.0)),
            }

        elif model_id == "sensor.pi_camera":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            active = bool(int(round(float(params.get("active", 0)))))
            states[comp_id] = {
                "kind": "camera_sensor",
                "powered": v_sup >= 2.8,
                "active": active,
                "vcc": round(v_sup, 2),
                "fps": int(params.get("fps", 30)),
            }

        elif model_id == "sensor.ttp223":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vout = get_node_series(pnodes.get("out") or pnodes.get("io") or pnodes.get("sig"))
            touched = bool(init_state.get("touched", int(round(float(params.get("touched", 0)))) == 1))
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "touch_sensor",
                "touched": touched,
                "vcc": round(v_sup, 2),
                "out_v": round((vout[-1] - vgnd[-1]) if (vout and vgnd) else (vout[-1] if vout else 0.0), 3),
            }

        elif model_id == "switch.limit":
            pressed = bool(init_state.get("pressed", int(round(float(params.get("pressed", 0)))) == 1))
            states[comp_id] = {"kind": "limit_switch", "pressed": pressed, "closed": pressed}

        elif model_id == "switch.rocker":
            closed = bool(init_state.get("closed", float(params.get("closed", params.get("position", 0))) > 0.5))
            states[comp_id] = {"kind": "rocker_switch", "closed": closed, "position": 1 if closed else 0}

        elif model_id == "passive.slide_potentiometer":
            vw = get_node_series(pnodes.get("2") or pnodes.get("wiper") or pnodes.get("w"))
            pos_val = float(init_state.get("position", params.get("position", 0.5)))
            if pos_val > 1.0:
                pos_val /= 100.0
            pos_val = max(0.0, min(1.0, pos_val))
            r_tot = max(float(params.get("resistance", 10000.0)), 1.0)
            states[comp_id] = {
                "kind": "potentiometer",
                "position": round(pos_val, 4),
                "wiper_voltage": round(vw[-1] if vw else 0.0, 3),
                "resistance_aw": round(r_tot * pos_val, 1),
                "resistance_wb": round(r_tot * (1.0 - pos_val), 1),
            }

        elif model_id == "source.battery_18650":
            vp = get_node_series(pnodes.get("positive") or pnodes.get("pos"))
            vn = get_node_series(pnodes.get("negative") or pnodes.get("neg"))
            vt = (vp[-1] - vn[-1]) if (vp and vn) else float(params.get("voltage", 3.7))
            states[comp_id] = {
                "kind": "battery",
                "voltage": round(vt, 3),
                "nominal_voltage": float(params.get("voltage", 3.7)),
                "capacity_mah": float(params.get("capacity_mah", 2600.0)),
            }

        elif model_id == "sensor.joystick":
            vvcc = get_node_series(pnodes.get("vcc"))
            vgnd = get_node_series(pnodes.get("gnd"))
            vvrx = get_node_series(pnodes.get("vrx"))
            vvry = get_node_series(pnodes.get("vry"))
            vsw = get_node_series(pnodes.get("sw"))
            jx = max(0.0, min(1.0, float(params.get("x", 0.5))))
            jy = max(0.0, min(1.0, float(params.get("y", 0.5))))
            sw_pressed = int(round(float(params.get("pressed", 0)))) == 1
            v_sup = (vvcc[-1] - vgnd[-1]) if (vvcc and vgnd) else 0.0
            states[comp_id] = {
                "kind": "joystick",
                "x": round(jx, 3),
                "y": round(jy, 3),
                "pressed": sw_pressed,
                "vcc": round(v_sup, 2),
                "vrx_v": round((vvrx[-1] - vgnd[-1]) if (vvrx and vgnd) else (vvrx[-1] if vvrx else 0.0), 3),
                "vry_v": round((vvry[-1] - vgnd[-1]) if (vvry and vgnd) else (vvry[-1] if vvry else 0.0), 3),
                "sw_v": round((vsw[-1] - vgnd[-1]) if (vsw and vgnd) else (vsw[-1] if vsw else 0.0), 3),
            }

        elif model_id == "passive.potentiometer":
            vw = get_node_series(pnodes.get("wiper") or pnodes.get("2") or pnodes.get("w"))
            raw_pos = init_state.get("position", init_state.get("wiper", params.get("position", 0.5)))
            pos_val = float(raw_pos)
            if pos_val > 1.0:
                pos_val /= 100.0
            pos_val = max(0.0, min(1.0, pos_val))
            r_tot = max(float(params.get("resistance") or params.get("total_resistance") or 10000.0), 1.0)
            states[comp_id] = {
                "kind": "potentiometer",
                "position": round(pos_val, 4),
                "wiper_voltage": round(vw[-1] if vw else 0.0, 3),
                "resistance_aw": round(r_tot * pos_val, 1),
                "resistance_wb": round(r_tot * (1.0 - pos_val), 1),
            }


        elif model_id in {
            "mechanical.joint", "mechanical.revolute_joint", "mechanical.prismatic_joint",
            "mechanical.link", "robotics.robotic_arm", "robotics.wheel",
            "robotics.differential_drive", "robotics.chassis", "mechanical.constraint",
            "sensor.encoder", "mechanical.motor_load_coupling",
            "mechanical.mass", "mechanical.spring", "mechanical.damper",
            "mechanical.friction", "mechanical.gear", "mechanical.gear_train",
            "mechanical.rack_and_pinion", "mechanical.pulley", "mechanical.belt",
            "mechanical.shaft", "mechanical.flywheel", "mechanical.rotational_inertia",
            "mechanical.load",
        }:
            # Find upstream motor/servo drive speed & torque across connected components
            drive_rpm = 0.0
            drive_torque = 0.0
            for other_id, other_st in states.items():
                if other_st.get("kind") == "dc_motor":
                    drive_rpm = float(other_st.get("rpm", 0.0))
                    drive_torque = float(other_st.get("torque_mnm", 0.0)) / 1000.0
                    break
            if abs(drive_rpm) < 1e-3:
                # Check if any voltage source in circuit supplies power
                for other_c in experiment.components:
                    if other_c.model_id == "source.voltage_ideal":
                        v_sup = float(other_c.parameters.get("voltage", 0.0))
                        if abs(v_sup) > 0.1:
                            drive_rpm = v_sup * 120.0
                            drive_torque = v_sup * 0.015
                            break

            omega_in = drive_rpm * 2.0 * math.pi / 60.0

            if model_id == "mechanical.gear_train":
                ratio = max(float(params.get("ratio", 4.0)), 0.01)
                eff = float(params.get("efficiency", 0.92))
                out_rpm = drive_rpm / ratio
                out_torque = drive_torque * ratio * eff
                states[comp_id] = {
                    "kind": "gear_train",
                    "input_rpm": round(drive_rpm, 1),
                    "rpm": round(out_rpm, 1),
                    "ratio": ratio,
                    "torque_nm": round(out_torque, 4),
                    "active": abs(out_rpm) > 1.0,
                }
            elif model_id == "mechanical.gear":
                teeth = max(float(params.get("teeth", 24.0)), 4.0)
                states[comp_id] = {
                    "kind": "gear",
                    "rpm": round(drive_rpm, 1),
                    "teeth": int(teeth),
                    "torque_nm": round(drive_torque, 4),
                    "active": abs(drive_rpm) > 1.0,
                }
            elif model_id in {"mechanical.pulley", "mechanical.belt"}:
                ratio = max(float(params.get("ratio", 1.5 if model_id == "mechanical.belt" else 1.0)), 0.01)
                eff = float(params.get("efficiency", 0.96))
                out_rpm = drive_rpm / ratio
                states[comp_id] = {
                    "kind": "belt_pulley",
                    "rpm": round(out_rpm, 1),
                    "torque_nm": round(drive_torque * ratio * eff, 4),
                    "active": abs(out_rpm) > 1.0,
                }
            elif model_id in {"mechanical.flywheel", "mechanical.rotational_inertia"}:
                inertia = max(float(params.get("inertia", 0.05)), 1e-5)
                ke_j = 0.5 * inertia * (omega_in ** 2)
                states[comp_id] = {
                    "kind": "flywheel",
                    "rpm": round(drive_rpm, 1),
                    "inertia": inertia,
                    "stored_energy_j": round(ke_j, 4),
                    "angular_momentum": round(inertia * omega_in, 4),
                    "active": abs(drive_rpm) > 1.0,
                }
            elif model_id in {"mechanical.shaft", "mechanical.motor_load_coupling", "mechanical.load", "mechanical.friction"}:
                load_tq = float(params.get("torque_nm", 0.0))
                net_rpm = drive_rpm * (0.85 if model_id in {"mechanical.load", "mechanical.friction"} else 0.98)
                states[comp_id] = {
                    "kind": "drivetrain",
                    "rpm": round(net_rpm, 1),
                    "torque_nm": round(max(0.0, drive_torque - load_tq), 4),
                    "active": abs(net_rpm) > 1.0,
                }
            elif model_id == "mechanical.rack_and_pinion":
                r_p = float(params.get("pitch_radius", 0.025))
                stroke = float(params.get("stroke", 0.20))
                lin_vel = omega_in * r_p
                disp = max(-stroke, min(stroke, lin_vel * 0.5))
                states[comp_id] = {
                    "kind": "rack_pinion",
                    "rpm": round(drive_rpm, 1),
                    "linear_velocity_mps": round(lin_vel, 3),
                    "displacement_m": round(disp, 4),
                    "active": abs(drive_rpm) > 1.0,
                }
            elif model_id in {"robotics.wheel", "robotics.differential_drive", "robotics.chassis"}:
                r_w = float(params.get("radius", params.get("wheel_radius", 0.05)))
                lin_v = omega_in * r_w
                states[comp_id] = {
                    "kind": "vehicle",
                    "rpm": round(drive_rpm, 1),
                    "linear_velocity_mps": round(lin_v, 3),
                    "active": abs(drive_rpm) > 1.0,
                }
            elif model_id == "robotics.robotic_arm":
                l1 = float(params.get("l1", 0.25))
                l2 = float(params.get("l2", 0.20))
                v1 = get_node_series(pnodes.get("joint1_pwm"))
                v2 = get_node_series(pnodes.get("joint2_pwm"))
                t1 = float(params.get("theta1_deg", 35.0)) + ((v1[-1] * 18.0) if v1 and abs(v1[-1]) > 0.05 else (drive_rpm * 0.05))
                t2 = float(params.get("theta2_deg", 45.0)) + ((v2[-1] * 18.0) if v2 and abs(v2[-1]) > 0.05 else (drive_rpm * 0.03))
                r1, r2 = math.radians(t1), math.radians(t1 + t2)
                x_ee = l1 * math.cos(r1) + l2 * math.cos(r2)
                y_ee = l1 * math.sin(r1) + l2 * math.sin(r2)
                states[comp_id] = {
                    "kind": "robotic_arm",
                    "theta1_deg": round(t1, 1),
                    "theta2_deg": round(t2, 1),
                    "end_effector_x": round(x_ee, 3),
                    "end_effector_y": round(y_ee, 3),
                }
            elif model_id == "sensor.encoder":
                ppr = float(params.get("ppr", 360.0))
                freq_hz = abs(drive_rpm) / 60.0 * ppr
                states[comp_id] = {
                    "kind": "encoder",
                    "rpm": round(drive_rpm, 1),
                    "pulse_freq_hz": round(freq_hz, 1),
                    "active": freq_hz > 0.1,
                }
            else:
                # Joint, revolute_joint, prismatic_joint, link, constraint, mass, spring, damper
                angle = float(params.get("angle_deg", 0.0)) + (drive_rpm * 0.08 if "revolute" in model_id else 0.0)
                disp = float(params.get("displacement", 0.0)) + (drive_rpm * 0.0002 if "prismatic" in model_id or "spring" in model_id else 0.0)
                states[comp_id] = {
                    "kind": "mechanical",
                    "angle_deg": round(angle, 1),
                    "displacement_m": round(disp, 4),
                    "rpm": round(drive_rpm, 1),
                    "active": abs(drive_rpm) > 1.0,
                }


        elif model_id.startswith("ic."):
            vcc_node = (
                pnodes.get("vcc")
                or pnodes.get("vdd")
                or pnodes.get("v_pos")
                or pnodes.get("vin")
                or pnodes.get("vcc1")
                or pnodes.get("vbat")
            )
            gnd_node = (
                pnodes.get("gnd")
                or pnodes.get("gnd1")
                or pnodes.get("dgnd")
                or pnodes.get("agnd")
                or pnodes.get("v_neg")
                or pnodes.get("gnd_log")
                or "0"
            )
            vcc_series = get_node_series(vcc_node)
            gnd_series = get_node_series(gnd_node)
            v_sup = (vcc_series[-1] if vcc_series else 0.0) - (gnd_series[-1] if gnd_series else 0.0)
            powered = abs(v_sup) >= 1.8

            def pin_v(pin_name: str, ref_v: float = 0.0) -> float:
                s = get_node_series(pnodes.get(pin_name))
                return round((s[-1] if s else 0.0) - ref_v, 3)

            g_last = gnd_series[-1] if gnd_series else 0.0

            if model_id in {"ic.lm7805", "ic.lm317", "ic.ams1117_3v3"}:
                v_out = pin_v("vout", g_last)
                states[comp_id] = {
                    "kind": "regulator",
                    "vin": round(v_sup, 3),
                    "vout": v_out,
                    "active": v_out > 0.5,
                }
            elif model_id in {"ic.ne555", "ic.ne556"}:
                out_pin = "out" if model_id == "ic.ne555" else "out1"
                out_series = get_node_series(pnodes.get(out_pin))
                v_out = (out_series[-1] if out_series else 0.0) - g_last
                est_hz = _estimate_frequency(tran_times, out_series) if len(out_series) >= 4 else 0.0
                states[comp_id] = {
                    "kind": "timer_ic",
                    "vcc": round(v_sup, 2),
                    "out_v": round(v_out, 3),
                    "frequency_hz": est_hz,
                    "active": powered or abs(v_out) > 0.5,
                }
            elif model_id in {"ic.lm358", "ic.lm741", "ic.tl072", "ic.lm393"}:
                o1_pin = "out" if model_id == "ic.lm741" else "out1"
                v_o1 = pin_v(o1_pin, g_last)
                entry = {
                    "kind": "opamp_ic",
                    "vcc": round(v_sup, 2),
                    "out1_v": v_o1,
                    "active": powered or abs(v_o1) > 0.1,
                }
                if "out2" in pnodes:
                    entry["out2_v"] = pin_v("out2", g_last)
                states[comp_id] = entry
            elif model_id in {"ic.l293d", "ic.uln2003", "ic.a4988"}:
                vm_node = pnodes.get("vcc2") or pnodes.get("vmot") or vcc_node
                vm_series = get_node_series(vm_node)
                vm = (vm_series[-1] if vm_series else 0.0) - g_last
                o1_pin = "1a" if model_id == "ic.a4988" else "out1"
                o2_pin = "1b" if model_id == "ic.a4988" else "out2"
                states[comp_id] = {
                    "kind": "driver_ic",
                    "logic_v": round(v_sup, 2),
                    "motor_v": round(vm, 2),
                    "out1_v": pin_v(o1_pin, g_last),
                    "out2_v": pin_v(o2_pin, g_last),
                    "active": powered or abs(vm) >= 2.0,
                }
            elif model_id in {"ic.74hc00", "ic.74hc02", "ic.74hc04", "ic.74hc08", "ic.74hc32", "ic.74hc86"}:
                y_pins = [f"y{i}" for i in range(1, 7 if model_id == "ic.74hc04" else 5)]
                pin_voltages = {yp: pin_v(yp, g_last) for yp in y_pins}
                states[comp_id] = {
                    "kind": "logic_gate_ic",
                    "vcc": round(v_sup, 2),
                    "outputs": pin_voltages,
                    "y1_v": pin_voltages.get("y1", 0.0),
                    "active": powered,
                }
            elif model_id == "ic.74hc138":
                y_pins = {f"y{i}": pin_v(f"y{i}", g_last) for i in range(8)}
                states[comp_id] = {
                    "kind": "decoder_ic",
                    "vcc": round(v_sup, 2),
                    "outputs": y_pins,
                    "active": powered,
                }
            elif model_id == "ic.74ls47":
                segs = {sp: pin_v(sp, g_last) for sp in ("a_seg", "b_seg", "c_seg", "d_seg", "e_seg", "f_seg", "g_seg")}
                states[comp_id] = {
                    "kind": "bcd_decoder_ic",
                    "vcc": round(v_sup, 2),
                    "segments": segs,
                    "active": powered,
                }
            elif model_id == "ic.74hc595":
                q_pins = {qp: pin_v(qp, g_last) for qp in ("qa", "qb", "qc", "qd", "qe", "qf", "qg", "qh")}
                states[comp_id] = {
                    "kind": "shift_register_ic",
                    "vcc": round(v_sup, 2),
                    "outputs": q_pins,
                    "qh_prime_v": pin_v("qh_prime", g_last),
                    "active": powered,
                }
            elif model_id == "ic.cd4017":
                q_pins = {f"q{i}": pin_v(f"q{i}", g_last) for i in range(10)}
                states[comp_id] = {
                    "kind": "counter_ic",
                    "vcc": round(v_sup, 2),
                    "outputs": q_pins,
                    "co_v": pin_v("co", g_last),
                    "active": powered,
                }
            elif model_id == "ic.cd4051":
                states[comp_id] = {
                    "kind": "analog_mux_ic",
                    "vcc": round(v_sup, 2),
                    "com_v": pin_v("com", g_last),
                    "active": powered,
                }
            elif model_id == "ic.4n35":
                v_led = pin_v("anode") - pin_v("cathode")
                v_ce = pin_v("collector") - pin_v("emitter")
                states[comp_id] = {
                    "kind": "optocoupler_ic",
                    "vf": round(v_led, 3),
                    "vce": round(v_ce, 3),
                    "active": v_led > 1.05,
                }
            elif model_id == "ic.max232":
                states[comp_id] = {
                    "kind": "transceiver_ic",
                    "vcc": round(v_sup, 2),
                    "v_pos": pin_v("v_pos", g_last),
                    "v_neg": pin_v("v_neg", g_last),
                    "t1out_v": pin_v("t1out", g_last),
                    "r1out_v": pin_v("r1out", g_last),
                    "active": powered,
                }
            elif model_id == "ic.mcp3008":
                states[comp_id] = {
                    "kind": "adc_ic",
                    "vdd": round(v_sup, 2),
                    "ch0_v": pin_v("ch0", g_last),
                    "dout_v": pin_v("dout", g_last),
                    "active": powered,
                }
            elif model_id == "ic.pcf8574":
                p_pins = {f"p{i}": pin_v(f"p{i}", g_last) for i in range(8)}
                states[comp_id] = {
                    "kind": "io_expander_ic",
                    "vcc": round(v_sup, 2),
                    "ports": p_pins,
                    "int_v": pin_v("int_pin", g_last),
                    "sda_v": pin_v("sda", g_last),
                    "active": powered,
                }
            elif model_id == "ic.ds1307":
                sqw_series = get_node_series(pnodes.get("sqw"))
                sqw_hz = _estimate_frequency(tran_times, sqw_series) if len(sqw_series) >= 4 else 0.0
                states[comp_id] = {
                    "kind": "rtc_ic",
                    "vcc": round(v_sup, 2),
                    "sqw_v": pin_v("sqw", g_last),
                    "sqw_hz": sqw_hz,
                    "sda_v": pin_v("sda", g_last),
                    "active": powered,
                }
            elif model_id == "ic.at24c256":
                states[comp_id] = {
                    "kind": "eeprom_ic",
                    "vcc": round(v_sup, 2),
                    "sda_v": pin_v("sda", g_last),
                    "active": powered,
                }
            else:
                states[comp_id] = {
                    "kind": "ic",
                    "vcc": round(v_sup, 2),
                    "active": powered,
                }

    return {
        "times": sampled_times,
        "components": states,
    }
