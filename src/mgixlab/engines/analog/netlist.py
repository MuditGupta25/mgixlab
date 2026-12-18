import math
import re
from pathlib import Path

from mgixlab.ir.analog import AnalogCircuitIR


def _numeric_value(value, parameter_name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"Invalid numeric value for {parameter_name}: {value!r}")
    return format(value, ".12g")


def _spice_name(instance_id, prefix):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", instance_id):
        raise ValueError(f"Invalid SPICE instance ID: {instance_id!r}")
    return instance_id if instance_id.upper().startswith(prefix) else prefix + instance_id


def generate_spice_netlist(
    ir: AnalogCircuitIR,
    data_path: str | None = None,
) -> str:
    if ir.analysis_type not in {"dc_operating_point", "transient"}:
        raise ValueError(f"Unsupported netlist analysis: {ir.analysis_type}")

    lines = ["MGIXLAB generated circuit"]
    used_names = set()
    used_instance_ids = set()
    model_cards = []

    for element in ir.elements:
        prefix = element.element_type.upper()
        instance_id = element.instance_id

        if instance_id.casefold() in used_instance_ids:
            raise ValueError(f"Duplicate SPICE element instance ID: {instance_id}")
        used_instance_ids.add(instance_id.casefold())

        if prefix not in {"R", "V", "I", "C", "L", "D", "Q", "B"}:
            raise ValueError(f"Unsupported SPICE element type: {prefix}")

        name = _spice_name(instance_id, prefix)
        if name.upper() in used_names:
            raise ValueError(f"Duplicate SPICE element name: {name}")
        used_names.add(name.upper())

        nodes = element.nodes or [element.positive_node, element.negative_node]
        params = element.parameters

        if prefix == "B":
            if params.get("spice_line"):
                lines.append(str(params["spice_line"]))
                continue
            expr = re.sub(r"\bV\(0\)", "0", str(params["expression"]))
            kind = str(params.get("source_kind", "V")).upper()
            if kind not in {"V", "I"}:
                raise ValueError(f"Unsupported behavioral source kind: {kind}")
            lines.append(f"{name} {nodes[0]} {nodes[-1]} {kind}={{{expr}}}")
            continue

        if prefix == "D":
            isat = _numeric_value(params["saturation_current"], "saturation_current")
            emission = _numeric_value(params["emission_coefficient"], "emission_coefficient")
            if float(isat) <= 0 or float(emission) <= 0:
                raise ValueError("Diode parameters must be positive.")
            model_name = "MGIXD_" + re.sub(r"[^A-Za-z0-9_]", "_", instance_id)
            lines.append(f"{name} {nodes[0]} {nodes[1]} {model_name}")
            model_cards.append(f".model {model_name} D(Is={isat} N={emission})")
            continue

        if prefix == "Q":
            if len(nodes) != 3:
                raise ValueError("An NPN BJT requires collector, base, and emitter nodes.")
            isat = _numeric_value(params["saturation_current"], "saturation_current")
            beta = _numeric_value(params["forward_beta"], "forward_beta")
            early = _numeric_value(params["early_voltage"], "early_voltage")
            if min(float(isat), float(beta), float(early)) <= 0:
                raise ValueError("BJT model parameters must be positive.")
            bjt_pol = str(params.get("polarity", "NPN")).upper()
            if bjt_pol not in {"NPN", "PNP"}:
                bjt_pol = "NPN"
            model_name = "MGIXQ_" + re.sub(r"[^A-Za-z0-9_]", "_", instance_id)
            lines.append(f"{name} {nodes[0]} {nodes[1]} {nodes[2]} {model_name}")
            model_cards.append(
                f".model {model_name} {bjt_pol}(Is={isat} Bf={beta} Vaf={early})"
            )
            continue

        a, b = nodes[0], nodes[-1]
        parameter = {
            "R": "resistance", "V": "voltage", "I": "current",
            "C": "capacitance", "L": "inductance",
        }[prefix]
        value = params[parameter]
        numeric = _numeric_value(value, parameter)

        if prefix in {"R", "C", "L"} and value <= 0:
            raise ValueError(f"{parameter.capitalize()} must be positive.")

        if prefix == "L":
            _init_bi = ir.analysis_settings.get("_initial_branch_currents") or ir.analysis_settings.get("initial_branch_currents") or {}
            _l_ic = None
            if isinstance(_init_bi, dict):
                for _bk, _bv in _init_bi.items():
                    if not isinstance(_bv, (int, float)) or not math.isfinite(_bv):
                        continue
                    _clean_bk = str(_bk).split(":", 1)[-1].strip().casefold()
                    if _clean_bk in {instance_id.casefold(), name.casefold()}:
                        _l_ic = float(_bv)
                        break
            if _l_ic is not None:
                lines.append(f"{name} {a} {b} {numeric} ic={_numeric_value(_l_ic, 'ic_current')}")
            else:
                lines.append(f"{name} {a} {b} {numeric}")
            continue

        if prefix == "V" and "pwl" in params:
            _pwl_clean = []
            _prev_t = -1.0
            for _t, _v in params["pwl"]:
                _tf = max(0.0, float(_t))
                if _prev_t >= 0.0 and (_tf - _prev_t) < 1e-7:
                    _tf = _prev_t + 1e-7
                _prev_t = _tf
                _pwl_clean.append((_tf, float(_v)))
            if _pwl_clean and _pwl_clean[0][0] > 0.0:
                _pwl_clean.insert(0, (0.0, _pwl_clean[0][1]))
            pts = " ".join(f"{t:.12g} {v:.12g}" for t, v in _pwl_clean)
            lines.append(f"{name} {a} {b} DC {numeric} PWL({pts})")
        elif prefix == "V" and "v_low" in params and "v_high" in params:
            v_low_f = float(params["v_low"])
            v_high_f = float(params["v_high"])
            period = float(params["period"])
            duty = max(0.0, min(1.0, float(params["duty"])))
            if ir.analysis_settings.get("_is_probe") and period <= 0.005:
                v_avg = _numeric_value(v_low_f + duty * (v_high_f - v_low_f), "v_avg")
                lines.append(f"{name} {a} {b} DC {v_avg}")
                continue
            _span_s = max(
                float(ir.analysis_settings.get("stop_time", 0.02))
                - float(ir.analysis_settings.get("start_time", 0.0)),
                1e-9,
            )
            if 0.0 < period < 0.004 and _span_s / period > 25.0:
                period = min(0.004, max(period, _span_s / 25.0))
            _default_phase = float(ir.analysis_settings.get("window_start_time", 0.0) or 0.0)
            _raw_phase = params.get("phase_offset_s")
            phase_s = (float(_raw_phase if _raw_phase is not None else _default_phase) % period) if period > 0 else 0.0
            tr_f = max(period * 0.025, min(2e-5, period * 0.05))
            t_high = duty * period
            per = _numeric_value(period, "period")
            tr = _numeric_value(tr_f, "rise_time")
            if phase_s <= 1e-11 or abs(phase_s - period) <= 1e-11:
                v1 = _numeric_value(v_low_f, "v_low")
                v2 = _numeric_value(v_high_f, "v_high")
                pw = _numeric_value(max(t_high - tr_f, 1e-9), "pulse_width")
                lines.append(f"{name} {a} {b} DC {numeric} PULSE({v1} {v2} 0 {tr} {tr} {pw} {per})")
            elif phase_s < t_high:
                rem_high = t_high - phase_s
                low_dur = period - t_high
                if rem_high <= tr_f * 1.5:
                    v1 = _numeric_value(v_low_f, "v_low")
                    v2 = _numeric_value(v_high_f, "v_high")
                    td = _numeric_value(max(period - phase_s, 0.0), "delay_time")
                    pw = _numeric_value(max(t_high - tr_f, 1e-9), "pulse_width")
                    lines.append(f"{name} {a} {b} DC {numeric} PULSE({v1} {v2} {td} {tr} {tr} {pw} {per})")
                else:
                    v1 = _numeric_value(v_high_f, "v_high")
                    v2 = _numeric_value(v_low_f, "v_low")
                    td = _numeric_value(max(rem_high - tr_f, 0.0), "delay_time")
                    pw_low = _numeric_value(max(low_dur - tr_f, 1e-9), "pulse_width")
                    lines.append(f"{name} {a} {b} DC {numeric} PULSE({v1} {v2} {td} {tr} {tr} {pw_low} {per})")
            else:
                v1 = _numeric_value(v_low_f, "v_low")
                v2 = _numeric_value(v_high_f, "v_high")
                td = _numeric_value(max(period - phase_s, 0.0), "delay_time")
                pw = _numeric_value(max(t_high - tr_f, 1e-9), "pulse_width")
                lines.append(f"{name} {a} {b} DC {numeric} PULSE({v1} {v2} {td} {tr} {tr} {pw} {per})")
        elif prefix in {"V", "I"}:
            lines.append(f"{name} {a} {b} DC {numeric}")
        else:
            lines.append(f"{name} {a} {b} {numeric}")

    lines.extend(model_cards)
    _gmin_s = -1 if ir.analysis_settings.get("_use_uic") else 1
    if ir.analysis_type == "transient":
        if len(ir.elements) >= 60:
            lines.append(f".options noacct reltol=0.015 abstol=2e-6 vntol=5e-4 chgtol=2e-8 trtol=7 xtrtol=7 itl1=200 itl2=80 itl4=80 gminsteps={_gmin_s} srcsteps={_gmin_s} method=gear")
        else:
            lines.append(f".options noacct reltol=0.01 abstol=1e-6 vntol=2e-4 chgtol=1e-8 trtol=7 xtrtol=7 itl1=200 itl2=80 itl4=80 gminsteps={_gmin_s} srcsteps={_gmin_s} method=gear")
    else:
        lines.append(f".options noacct reltol=0.005 abstol=1e-7 vntol=1e-4 chgtol=1e-9 trtol=2 xtrtol=7 itl1=200 itl2=80 itl4=80 gminsteps={_gmin_s} srcsteps={_gmin_s} method=gear")

    if ir.analysis_type == "dc_operating_point":
        requested = [
            f"print v({node.id})"
            for node in ir.nodes if not node.reference
        ]

        for element in ir.elements:
            prefix = element.element_type.upper()
            name = _spice_name(element.instance_id, prefix)
            if prefix == "D":
                requested.append(f"print @{name}[id]")
            elif prefix in {"L", "V"}:
                requested.append(f"print {name}#branch")
            elif prefix == "Q":
                requested.extend([
                    f"print @{name}[ic]",
                    f"print @{name}[ib]",
                    f"print @{name}[ie]",
                ])

        lines.extend([
            ".control", "set noaskquit", "op", "print all",
            *requested, "quit", ".endc", ".end",
        ])
        return "\n".join(lines) + "\n"

    settings = ir.analysis_settings
    step = _numeric_value(settings.get("time_step", 1e-4), "time_step")
    stop = _numeric_value(settings.get("stop_time", 0.1), "stop_time")
    start = _numeric_value(settings.get("start_time", 0.0), "start_time")
    _default_max = max(float(step), (float(stop) - float(start)) / 400.0)
    maximum = _numeric_value(
        settings.get("max_time_step", _default_max),
        "max_time_step",
    )

    if float(step) <= 0 or float(maximum) <= 0:
        raise ValueError("Transient time steps must be positive.")
    if float(stop) <= float(start):
        raise ValueError("Transient stop_time must exceed start_time.")

    if not data_path:
        data_path = "mgixlab_transient.dat"

    # Restrict the generated output path to a simple filename.
    if Path(data_path).name != data_path:
        raise ValueError("Transient data_path must be a filename, not a path.")

    if getattr(ir, "transient_vectors", None):
        vectors = [vec_expr for vec_expr, _, _ in ir.transient_vectors]
    else:
        vectors = [
            f"v({node.id})" for node in ir.nodes if not node.reference
        ]
    if not vectors:
        raise ValueError("Transient analysis has no non-reference nodes to record.")

    init_node_v = settings.get("_initial_node_voltages") or {}
    init_branch_i = settings.get("_initial_branch_currents") or settings.get("initial_branch_currents") or {}
    ic_terms = []
    if isinstance(init_node_v, dict) and init_node_v:
        vsrc_driven: set[str] = set()
        for el in ir.elements:
            et = el.element_type.upper()
            sp_expr = str(el.parameters.get("spice_expr") or "").strip().upper()
            if et in {"V", "E"} or (et == "B" and (str(el.parameters.get("source_kind", "V")).upper() == "V" or sp_expr.startswith("V="))):
                for nd in el.nodes:
                    if nd != "0":
                        vsrc_driven.add(nd.casefold())
        valid_non_ref = {
            node.id.casefold(): node.id
            for node in ir.nodes
            if not node.reference and node.id.casefold() not in vsrc_driven
        }
        for raw_k, raw_v in init_node_v.items():
            if not isinstance(raw_v, (int, float)) or not math.isfinite(raw_v):
                continue
            clean_k = str(raw_k).split(":", 1)[-1].strip().casefold()
            if clean_k in valid_non_ref:
                ic_terms.append(f"V({valid_non_ref[clean_k]})={_numeric_value(float(raw_v), 'ic_voltage')}")
    if ic_terms:
        lines.append(".ic " + " ".join(ic_terms))

    tran_command = f"tran {step} {stop} {start} {maximum}"
    if not settings.get("initial_conditions", True) or (settings.get("_use_uic") and ic_terms):
        tran_command += " uic"

    lines.extend([
        ".control",
        "set noaskquit",
        f"set num_threads={1 if len(ir.elements) < 250 else 6}",
        "set wr_singlescale",
        tran_command,
        "linearize",
        f"wrdata {data_path} " + " ".join(vectors),
        "quit",
        ".endc",
        ".end",
    ])
    return "\n".join(lines) + "\n"
