import re
import math
from mgixlab.components._solver_bridge import expand_port_aliases, expand_port_refs, get_port_alias_groups, normalize_solver_model_id
from mgixlab.engines.analog.ic_models import compile_behavioral_ic, get_internal_union_groups
from mgixlab.engines.embedded.firmware import run_mcu_firmware
from mgixlab.experiments.schema import Connection, Endpoint, Experiment
from mgixlab.ir.analog import AnalogCircuitIR, AnalogElement, AnalogNode
from mgixlab.models.registry import ComponentModelRegistry, create_builtin_registry
from mgixlab.experiments.breadboard import breadboard_hole_group


class UnionFind:
    def __init__(self):
        self.parent = {}

    def add(self, item):
        self.parent.setdefault(item, item)

    def find(self, item):
        self.add(item)
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _parameter_values(component, model):
    values = dict(component.parameters)
    for definition in model.parameters:
        if definition.id not in values and definition.default is not None:
            values[definition.id] = definition.default
    return values


_DEFAULT_BUILTIN_REGISTRY: ComponentModelRegistry | None = None


def _get_default_builtin_registry() -> ComponentModelRegistry:
    global _DEFAULT_BUILTIN_REGISTRY
    if _DEFAULT_BUILTIN_REGISTRY is None:
        _DEFAULT_BUILTIN_REGISTRY = create_builtin_registry()
    return _DEFAULT_BUILTIN_REGISTRY


def compile_analog_ir(
    experiment: Experiment,
    registry: ComponentModelRegistry | None = None,
    analysis_type: str = "dc_operating_point",
    analysis_settings: dict | None = None,
    sense_voltages: dict[str, dict[str, float]] | None = None,
    sense_waveforms: dict[str, dict[str, list[tuple[float, float]]]] | None = None,
) -> AnalogCircuitIR:
    registry = registry or _get_default_builtin_registry()
    settings = dict(analysis_settings or {})
    sense_voltages = dict(sense_voltages or {})
    sense_waveforms = dict(sense_waveforms or {})
    if isinstance(settings.get("_prefilled_sense_voltages"), dict):
        for _mk, _mv in settings["_prefilled_sense_voltages"].items():
            sense_voltages.setdefault(_mk, _mv)
    if isinstance(settings.get("_prefilled_sense_waveforms"), dict):
        for _mk, _mv in settings["_prefilled_sense_waveforms"].items():
            sense_waveforms.setdefault(_mk, _mv)

    if analysis_type not in {"dc_operating_point", "transient"}:
        raise ValueError(f"Unsupported analog analysis type: {analysis_type}")

    stop_time_ms = float(settings.get("stop_time", 0.02)) * 1000.0 if analysis_type == "transient" else 20.0

    uf = UnionFind()
    port_refs = {}
    ground_refs = []
    component_models = {}
    component_ports = {}
    parameter_values = {}
    component_init_states = {}
    breadboard_refs = []
    mcu_reports = {}

    wired_ports: set[tuple[str, str]] = set()
    expand_port_refs(component_models, port_refs)
    for raw_connection in experiment.connections:
        conn = raw_connection if isinstance(raw_connection, Connection) else Connection.model_validate(raw_connection)
        for raw_ep in conn.endpoints:
            ep = raw_ep if isinstance(raw_ep, Endpoint) else Endpoint.model_validate(raw_ep)
            if ep.kind == "port" and ep.component_id and ep.port_id:
                wired_ports.add((ep.component_id, ep.port_id))

    from mgixlab.components._solver_bridge import normalize_solver_model_id as _norm_mid

    peripherals_list: list[dict] = []
    _mcu_ids = {
        c.id for c in experiment.components
        if (registry.get(c.model_id, c.model_version) and registry.get(c.model_id, c.model_version).capabilities.get("mcu_model"))
    }
    for comp in experiment.components:
        m = registry.get(comp.model_id, comp.model_version)
        if m:
            norm_mid = _norm_mid(m.id)
            fam = m.capabilities.get("component_family")
            if not fam and norm_mid == "display.lcd_character":
                fam = "lcd_character"
            if not fam and norm_mid in {
                "sensor.bmp280", "ic.ds3231", "sensor.hx711",
                "display.max7219_matrix", "display.tm1637",
                "interface.microsd_module", "sensor.joystick", "sensor.hall_a3144",
            }:
                fam = norm_mid.split(".")[-1]
            if fam in {
                "oled_display", "neopixel_ring", "dht22", "imu_sensor",
                "lcd_character", "seven_segment", "ultrasonic",
                "bmp280", "ds3231", "hx711", "max7219_matrix",
                "tm1637", "microsd_module", "joystick", "hall_a3144",
            }:
                wired_to_mcu = []
                for raw_c in experiment.connections:
                    c_obj = raw_c if isinstance(raw_c, Connection) else Connection.model_validate(raw_c)
                    eps = [ep if isinstance(ep, Endpoint) else Endpoint.model_validate(ep) for ep in c_obj.endpoints]
                    port_eps = [ep for ep in eps if ep.kind == "port" and ep.component_id and ep.port_id]
                    if len(port_eps) >= 2:
                        e0, e1 = port_eps[0], port_eps[1]
                        if e0.component_id == comp.id and e1.component_id in _mcu_ids:
                            wired_to_mcu.append({"pin": e0.port_id, "mcu_id": e1.component_id, "mcu_pin": e1.port_id})
                        elif e1.component_id == comp.id and e0.component_id in _mcu_ids:
                            wired_to_mcu.append({"pin": e1.port_id, "mcu_id": e0.component_id, "mcu_pin": e0.port_id})
                peripherals_list.append({
                    "id": comp.id,
                    "component_id": comp.id,
                    "model_id": norm_mid,
                    "family": fam,
                    "parameters": _parameter_values(comp, m),
                    "mcu_pins": wired_to_mcu,
                })

    for component in experiment.components:
        def _gnd_leak(tag: str, n: str, r_val: float = 1e9):
            if n and n != "0":
                elements.append(AnalogElement(
                    instance_id=f"R_{component.id}_{tag}",
                    model_id=model.id,
                    element_type="R",
                    positive_node=n,
                    negative_node="0",
                    nodes=[n, "0"],
                    parameters={"resistance": r_val},
                ))


        model = registry.get(component.model_id, component.model_version)
        if model is None:
            raise ValueError(f"Unsupported component model: {component.model_id}")

        component_models[component.id] = model
        values = _parameter_values(component, model)
        parameter_values[component.id] = values
        component_init_states[component.id] = dict(component.initial_state or {})

        if model.capabilities.get("physical_fixture"):
            component_ports[component.id] = []
            continue

        all_ports = component.ports or model.ports
        component_ports[component.id] = all_ports

        if model.capabilities.get("mcu_model"):
            vcc = float(values.get("logic_voltage", 5.0))
            firmware = str(values.get("firmware", ""))
            adc_bits = 12 if model.id in {"mcu.esp32", "mcu.esp32_s3", "mcu.stm32", "mcu.raspberry_pi_pico"} else 10
            port_ids = [p.id for p in all_ports]
            report = run_mcu_firmware(
                firmware=firmware,
                vcc=vcc,
                port_ids=port_ids,
                stop_time_ms=float(stop_time_ms) if ("_sim_tick" in settings or float(stop_time_ms) >= 50.0) else max(float(stop_time_ms), 250.0),
                adc_bits=adc_bits,
                sense_voltages=sense_voltages.get(component.id, {}),
                sense_waveforms=sense_waveforms.get(component.id, {}),
                peripherals=peripherals_list,
            )
            mcu_reports[component.id] = report
            driven_ids = {d.pin_id for d in report.drives}
            gnd_port = model.capabilities.get("gnd_port", "gnd")
            vcc_port = model.capabilities.get("vcc_port", "5v")
            gnd_aliases = [gp for gp in (gnd_port, "gnd", "gnd1", "gnd2", "gnd3") if (component.id, gp) in port_refs]
            if len(gnd_aliases) >= 2:
                base_gnd_ref = port_refs[(component.id, gnd_aliases[0])]
                for gp in gnd_aliases[1:]:
                    uf.union(base_gnd_ref, port_refs[(component.id, gp)])
            if gnd_aliases and (component.id, gnd_port) not in port_refs:
                gnd_port = gnd_aliases[0]
            has_pullup = any(d.mode == "input_pullup" for d in report.drives)
            active_ports = [
                p for p in all_ports
                if p.id == gnd_port
                or (p.id == vcc_port and (has_pullup or (component.id, p.id) in wired_ports))
                or p.id in driven_ids
                or (component.id, p.id) in wired_ports
            ]
        else:
            active_ports = all_ports

        for port in active_ports:
            if not component.id or not port.id:
                raise ValueError("Component or port identifier is missing.")
            ref = f"port:{component.id}:{port.id}"
            uf.add(ref)
            port_refs[(component.id, port.id)] = ref
            if port.properties.get("reference") or model.capabilities.get("reference"):
                ground_refs.append(ref)

        if model.capabilities.get("mcu_model"):
            gnd_aliases = [
                gp for gp in ("gnd", "gnd1", "gnd2", "gnd3", "gnd4", "gnd5", "gnd6", "gnd7", "agnd", "dgnd", "dbg_gnd")
                if (component.id, gp) in port_refs
            ]
            if len(gnd_aliases) >= 2:
                base_gnd_ref = port_refs[(component.id, gnd_aliases[0])]
                for gp in gnd_aliases[1:]:
                    uf.union(base_gnd_ref, port_refs[(component.id, gp)])
            if (component.id, "vbus") in port_refs and (component.id, "vsys") in port_refs:
                uf.union(port_refs[(component.id, "vbus")], port_refs[(component.id, "vsys")])
            if (component.id, "3v3") in port_refs and (component.id, "3v3_2") in port_refs:
                uf.union(port_refs[(component.id, "3v3")], port_refs[(component.id, "3v3_2")])
    _EXTRA_PORT_ALIASES = {
        "passive.potentiometer": [
            ("a", "1"),
            ("wiper", "2"),
            ("b", "3"),
        ],
    }
    for _comp in experiment.components:
        for _p1, _p2 in _EXTRA_PORT_ALIASES.get(_comp.model_id, []):
            _r1 = port_refs.get((_comp.id, _p1)) or f"port:{_comp.id}:{_p1}"
            _r2 = port_refs.get((_comp.id, _p2)) or f"port:{_comp.id}:{_p2}"
            uf.add(_r1)
            uf.add(_r2)
            uf.union(_r1, _r2)
            port_refs[(_comp.id, _p1)] = _r1
            port_refs[(_comp.id, _p2)] = _r2


    for component in experiment.components:
        model = component_models[component.id]
        caps = model.capabilities
        if caps.get("physical_fixture") or caps.get("reference") or caps.get("mcu_model") or caps.get("behavioral_ic") or model.id == "timer.ne555":
            continue
        if caps.get("switch_model") == "normally_open" or model.id in {"switch.pushbutton", "switch.push_button_no"} or str(caps.get("spice_element", "")).upper() == "S":
            continue
        if caps.get("behavioral_ic") or model.id == "timer.ne555":
            continue
        _CUSTOM_MAPPED_MODELS = {
            "instrument.voltmeter", "instrument.ammeter",
            "switch.spst", "switch.spdt", "switch.slide",
            "semiconductor.opamp_ideal", "ic.opamp", "semiconductor.zener_diode", "semiconductor.bjt_pnp",
            "semiconductor.mosfet_n", "semiconductor.mosfet_p",
            "sensor.photodiode", "timer.ne555", "source.force",
            "passive.transformer", "digital.clock", "digital.logic_gate",
            "digital.d_flipflop", "interface.adc", "interface.dac",
            "memory.ram", "communication.uart", "rf.antenna",
            "sensor.distance", "sensor.temperature", "sensor.light", "sensor.analog",
            "actuator.servo", "actuator.servo_motor", "actuator.stepper", "actuator.stepper_motor", "actuator.dc_motor", "audio.buzzer", "actuator.buzzer", "actuator.relay_5v", "switch.relay_5v",
        }
        if not caps.get("spice_element") or not caps.get("spice_terminals"):
            if model.id not in _CUSTOM_MAPPED_MODELS:
                raise ValueError(f"No analog compiler mapping for model: {model.id}")

        values = parameter_values[component.id]
        if caps.get("potentiometer_model") or model.id == "passive.potentiometer" or str(caps.get("spice_element", "")).upper() == "R_POT":
            init = getattr(component, "initial_state", None) or {}
            raw_pos = next(
                (src_d[k] for src_d in (init, values) for k in ("position", "wiper", "value", "ratio") if src_d.get(k) is not None),
                0.5,
            )
            position = float(raw_pos) / 100.0 if float(raw_pos) > 1.0 else float(raw_pos)
            position = max(0.0, min(1.0, position))
            a = port_refs.get((component.id, "a")) or port_refs.get((component.id, "1"))
            w = port_refs.get((component.id, "wiper")) or port_refs.get((component.id, "2"))
            b = port_refs.get((component.id, "b")) or port_refs.get((component.id, "3"))
            if a and w and position <= 1e-6:
                uf.union(a, w)
            if w and b and position >= 1.0 - 1e-6:
                uf.union(w, b)

    for raw_connection in experiment.connections:
        connection = raw_connection if isinstance(raw_connection, Connection) else Connection.model_validate(raw_connection)
        if len(connection.endpoints) < 2:
            raise ValueError(f"Incomplete connection: {connection.id}")
        refs = []
        for raw_endpoint in connection.endpoints:
            endpoint = raw_endpoint if isinstance(raw_endpoint, Endpoint) else Endpoint.model_validate(raw_endpoint)
            if endpoint.kind == "breadboard_hole":
                board_id = endpoint.breadboard_id
                hole_id = endpoint.hole_id
                board_model = component_models.get(board_id)

                if board_model is None:
                    raise ValueError(f"Unknown breadboard component: {board_id}")
                if (
                    (board_model.id != "physical.breadboard_830" and not board_model.capabilities.get("physical_fixture"))
                    or not board_model.capabilities.get("physical_fixture")
                ):
                    raise ValueError(f"Component {board_id} is not a supported breadboard.")
                if not hole_id:
                    raise ValueError(f"Breadboard hole identifier is missing on {board_id}.")
                try:
                    group = breadboard_hole_group(hole_id)
                except ValueError as exc:
                    raise ValueError(f"Invalid hole {hole_id!r} on breadboard {board_id}.") from exc

                ref = f"breadboard:{board_id}:{group}"
                uf.add(ref)
                breadboard_refs.append(ref)
                refs.append(ref)
                continue

            if endpoint.kind != "port":
                raise ValueError(f"Unsupported endpoint kind: {endpoint.kind}")

            key = (endpoint.component_id, endpoint.port_id)
            ref = port_refs.get(key)
            if ref is None and endpoint.port_id is not None:
                ref = port_refs.get((endpoint.component_id, str(endpoint.port_id).strip().lower()))
            if ref is None:
                raise ValueError(f"Unknown endpoint: {key}")
            refs.append(ref)
        for ref in refs[1:]:
            uf.union(refs[0], ref)

    for component in experiment.components:
        model = component_models[component.id]
        for group in get_internal_union_groups(normalize_solver_model_id(model.id)):
            refs_grp = [port_refs[(component.id, pid)] for pid in group if (component.id, pid) in port_refs]
            for r in refs_grp[1:]:
                uf.union(refs_grp[0], r)

    for component in experiment.components:
        model = component_models[component.id]
        if model.id == "mcu.stm32":
            for alias_g in ("gnd2", "gnd3"):
                if (component.id, "gnd") in port_refs and (component.id, alias_g) in port_refs:
                    uf.union(port_refs[(component.id, "gnd")], port_refs[(component.id, alias_g)])
            for alias_v in ("3v3_2", "vbat"):
                if (component.id, "3v3") in port_refs and (component.id, alias_v) in port_refs:
                    uf.union(port_refs[(component.id, "3v3")], port_refs[(component.id, alias_v)])
        if normalize_solver_model_id(model.id) == "mcu.raspberry_pi_pico":
            for alias_g in ("gnd2", "gnd3", "gnd4", "gnd5", "gnd6", "gnd7", "agnd", "dbg_gnd"):
                if (component.id, "gnd") in port_refs and (component.id, alias_g) in port_refs:
                    uf.union(port_refs[(component.id, "gnd")], port_refs[(component.id, alias_g)])
            if (component.id, "vbus") in port_refs and (component.id, "vsys") in port_refs:
                uf.union(port_refs[(component.id, "vbus")], port_refs[(component.id, "vsys")])
            if (component.id, "3v3") in port_refs and (component.id, "3v3_2") in port_refs:
                uf.union(port_refs[(component.id, "3v3")], port_refs[(component.id, "3v3_2")])
        if model.capabilities.get("switch_model") == "normally_open" or model.id in {"switch.pushbutton", "switch.push_button_no"} or str(model.capabilities.get("spice_element", "")).upper() == "S":
            if (component.id, "a") in port_refs and (component.id, "a2") in port_refs:
                uf.union(port_refs[(component.id, "a")], port_refs[(component.id, "a2")])
            if (component.id, "b") in port_refs and (component.id, "b2") in port_refs:
                uf.union(port_refs[(component.id, "b")], port_refs[(component.id, "b2")])
            expand_port_refs(component_models, port_refs)
            values = parameter_values[component.id]
            pressed = bool(component.initial_state.get("pressed", values.get("pressed", False)))
            if pressed and (component.id, "a") in port_refs and (component.id, "b") in port_refs:
                uf.union(port_refs[(component.id, "a")], port_refs[(component.id, "b")])

    expand_port_refs(component_models, port_refs)
    for component in experiment.components:
        model = component_models[component.id]
        pids = [pid for (cid, pid) in port_refs if cid == component.id]
        for grp in get_port_alias_groups(model.id, pids):
            grp_refs = [port_refs[(component.id, pid)] for pid in grp if (component.id, pid) in port_refs]
            for r in grp_refs[1:]:
                uf.union(grp_refs[0], r)

    if not ground_refs:
        for _comp in experiment.components:
            _m = component_models[_comp.id]
            if _m.capabilities.get("mcu_model"):
                _gp = _m.capabilities.get("gnd_port", "gnd")
                if (_comp.id, _gp) in port_refs:
                    ground_refs.append(port_refs[(_comp.id, _gp)])
                    break
    if not ground_refs:
        raise ValueError("No electrical reference node is defined.")
    for ref in ground_refs[1:]:
        uf.union(ground_refs[0], ref)

    reference_root = uf.find(ground_refs[0])
    all_refs = list(port_refs.values()) + breadboard_refs
    roots = sorted({uf.find(ref) for ref in all_refs})
    node_names = {}
    next_node = 1
    for root in roots:
        if root == reference_root:
            node_names[root] = "0"
        else:
            node_names[root] = f"n{next_node}"
            next_node += 1

    component_port_nodes: dict[str, dict[str, str]] = {}
    for (comp_id, port_id), ref in port_refs.items():
        component_port_nodes.setdefault(comp_id, {})[port_id] = node_names[uf.find(ref)]

    component_meta = {
        comp_id: {
            "model_id": component_models[comp_id].id,
            "parameters": parameter_values[comp_id],
            "initial_state": component_init_states[comp_id],
        }
        for comp_id in component_models
    }

    elements = []
    extra_nodes: list[AnalogNode] = []

    def add_element(component, model, element_type, terminal_ids, params, suffix=""):
        nodes = [
            node_names[uf.find(port_refs[(component.id, terminal)])]
            for terminal in terminal_ids
        ]
        if len(set(nodes)) != len(nodes):
            raise ValueError(
                f"Two or more terminals of {component.id} are connected to the same node."
            )
        elements.append(AnalogElement(
            instance_id=component.id + suffix,
            model_id=model.id,
            element_type=element_type,
            positive_node=nodes[0],
            negative_node=nodes[-1],
            nodes=nodes,
            parameters=params,
        ))

    mcu_input_nodes: dict[str, dict[str, str]] = {}
    mcu_telemetry: dict[str, dict] = {}
    mcu_electrical_specs: dict[str, dict] = {}

    for component in experiment.components:
        model = component_models[component.id]
        caps = model.capabilities
        values = parameter_values[component.id]

        if caps.get("reference") or caps.get("physical_fixture"):
            continue

        if caps.get("switch_model") == "normally_open" or model.id in {"switch.pushbutton", "switch.push_button_no"} or str(caps.get("spice_element", "")).upper() == "S":
            continue

        if caps.get("behavioral_ic") or model.id == "timer.ne555":
            compile_behavioral_ic(
                component=component,
                model=model,
                values={**values, **(getattr(component, "initial_state", None) or {})},
                port_nodes=component_port_nodes.get(component.id, {}),
                wired_ports=wired_ports,
                elements=elements,
                extra_nodes=extra_nodes,
                analysis_type=analysis_type,
                window_start_time=float(settings.get("window_start_time", 0.0) or 0.0),
            )
            continue

        if caps.get("mcu_model"):
            vcc = float(values.get("logic_voltage", 5.0))
            vcc_port = caps.get("vcc_port", "5v")
            gnd_port = caps.get("gnd_port", "gnd")
            is_3v3 = vcc <= 3.6
            r_out = 35.0 if is_3v3 else 25.0
            max_pin_v = 3.6 if is_3v3 else 5.5
            max_pin_ma = 40.0
            max_total_ma = 200.0

            gnd_node = node_names[uf.find(port_refs[(component.id, gnd_port)])]
            vcc_node = None
            if (component.id, vcc_port) in port_refs:
                cand_vcc = node_names[uf.find(port_refs[(component.id, vcc_port)])]
                if cand_vcc != gnd_node:
                    vcc_node = cand_vcc
                    elements.append(AnalogElement(
                        instance_id=f"{component.id}_VCC",
                        model_id=model.id,
                        element_type="V",
                        positive_node=vcc_node,
                        negative_node=gnd_node,
                        nodes=[vcc_node, gnd_node],
                        parameters={"voltage": vcc},
                    ))
            report = mcu_reports[component.id]
            mcu_telemetry[component.id] = {
                "model_name": model.name,
                "logic_voltage": vcc,
                "max_pin_current_ma": max_pin_ma,
                "max_pin_voltage": max_pin_v,
                "max7219_state": dict(getattr(report, "max7219_state", None) or {}),
                "serial_output": report.serial_output,
                "serial_lines": report.serial_lines,
                "pin_states": report.pin_states,
                "diagnostics": list(report.diagnostics),
                "servos": report.servos,
                "i2c_transactions": report.i2c_transactions,
                "spi_transactions": report.spi_transactions,
                "virtual_displays": report.virtual_displays,
                "neopixel_state": getattr(report, "neopixel_state", {}),
                "tm1637_state": getattr(report, "tm1637_state", {}),
                "pin_drives": getattr(report, "pin_drives", []),
                "electrical_alerts": [],
            }

            monitored_pins: dict[str, dict] = {}
            for p_id, n_id in component_port_nodes.get(component.id, {}).items():
                if p_id in {gnd_port, vcc_port, "5v", "3v3", "3v3_2", "vbus", "vin", "vsys", "vbat", "raw", "gnd", "gnd2", "gnd3", "gnd4", "agnd", "dgnd", "ftdi_blk", "ftdi_gnd", "ftdi_vcc"}:
                    continue
                monitored_pins[p_id] = {
                    "pin_node": n_id,
                    "int_node": None,
                    "r_out": r_out,
                    "is_output": False,
                }

            # Ensure wired MCU power rails (5V / logic_voltage and 3V3) have active DC sources
            for rail_port, rail_v in ((vcc_port, vcc), ("5v", 5.0), ("3v3", 3.3), ("ioref", vcc)):
                rail_ref = port_refs.get((component.id, rail_port))
                if rail_ref is None:
                    continue
                rail_node = node_names[uf.find(rail_ref)]
                if rail_node == gnd_node:
                    continue
                already_driven = any(
                    str(getattr(el, "element_type", "")).upper().startswith("V")
                    and {getattr(el, "positive_node", None), getattr(el, "negative_node", None)} == {rail_node, gnd_node}
                    for el in elements
                )
                if not already_driven:
                    elements.append(AnalogElement(
                        instance_id=f"{component.id}_{rail_port.upper()}_SUPPLY",
                        model_id=model.id,
                        element_type="V",
                        positive_node=rail_node,
                        negative_node=gnd_node,
                        nodes=[rail_node, gnd_node],
                        parameters={"voltage": rail_v},
                    ))

            for drive in report.drives:
                if (component.id, drive.pin_id) not in port_refs:
                    continue
                pin_node = node_names[uf.find(port_refs[(component.id, drive.pin_id)])]
                if drive.mode in {"input", "input_pullup"}:
                    mcu_input_nodes.setdefault(component.id, {})[drive.pin_id] = pin_node
                    if drive.mode == "input_pullup" and vcc_node and pin_node != vcc_node and pin_node != gnd_node:
                        elements.append(AnalogElement(
                            instance_id=f"{component.id}_{drive.pin_id.upper()}_PU",
                            model_id=model.id,
                            element_type="R",
                            positive_node=vcc_node,
                            negative_node=pin_node,
                            nodes=[vcc_node, pin_node],
                            parameters={"resistance": 30000.0},
                        ))
                    elif pin_node != gnd_node:
                        elements.append(AnalogElement(
                            instance_id=f"{component.id}_{drive.pin_id.upper()}_IN",
                            model_id=model.id,
                            element_type="R",
                            positive_node=pin_node,
                            negative_node=gnd_node,
                            nodes=[pin_node, gnd_node],
                            parameters={"resistance": 10000000.0},
                        ))
                    continue

                # Output pin: drive through internal GPIO source node + series output impedance r_out
                int_node = f"n{next_node}"
                next_node += 1
                extra_nodes.append(AnalogNode(id=int_node, reference=False))
                monitored_pins[drive.pin_id] = {
                    "pin_node": pin_node,
                    "int_node": int_node,
                    "r_out": r_out,
                    "is_output": True,
                }

                if drive.mode == "pwl":
                    dc_avg = drive.v_low + (drive.v_high - drive.v_low) * drive.duty
                    elements.append(AnalogElement(
                        instance_id=f"{component.id}_{drive.pin_id.upper()}_SRC",
                        model_id=model.id,
                        element_type="V",
                        positive_node=int_node,
                        negative_node=gnd_node,
                        nodes=[int_node, gnd_node],
                        parameters={
                            "voltage": dc_avg,
                            "pwl": drive.pwl_points,
                        },
                    ))
                elif drive.mode == "pwm":
                    period = 1.0 / max(drive.frequency, 1.0)
                    dc_avg = drive.v_low + (drive.v_high - drive.v_low) * drive.duty
                    elements.append(AnalogElement(
                        instance_id=f"{component.id}_{drive.pin_id.upper()}_SRC",
                        model_id=model.id,
                        element_type="V",
                        positive_node=int_node,
                        negative_node=gnd_node,
                        nodes=[int_node, gnd_node],
                        parameters={
                            "voltage": dc_avg,
                            "v_low": drive.v_low,
                            "v_high": drive.v_high,
                            "duty": drive.duty,
                            "period": period,
                            "phase_offset_s": float(getattr(drive, "phase_offset_s", 0.0)),
                        },
                    ))
                else:
                    elements.append(AnalogElement(
                        instance_id=f"{component.id}_{drive.pin_id.upper()}_SRC",
                        model_id=model.id,
                        element_type="V",
                        positive_node=int_node,
                        negative_node=gnd_node,
                        nodes=[int_node, gnd_node],
                        parameters={"voltage": drive.v_high},
                    ))

                elements.append(AnalogElement(
                    instance_id=f"{component.id}_{drive.pin_id.upper()}_ROUT",
                    model_id=model.id,
                    element_type="R",
                    positive_node=int_node,
                    negative_node=pin_node,
                    nodes=[int_node, pin_node],
                    parameters={"resistance": r_out},
                ))

            mcu_electrical_specs[component.id] = {
                "model_name": model.name,
                "logic_voltage": vcc,
                "max_pin_ma": max_pin_ma,
                "max_total_ma": max_total_ma,
                "max_pin_v": max_pin_v,
                "pins": monitored_pins,
            }
            continue

        if caps.get("potentiometer_model") or model.id == "passive.potentiometer" or str(caps.get("spice_element", "")).upper() == "R_POT":
            total = max(float(values.get("resistance") or values.get("total_resistance") or values.get("value") or 10000.0), 1.0)
            init = getattr(component, "initial_state", None) or {}
            raw_pos = next(
                (src_d[k] for src_d in (init, values) for k in ("position", "wiper", "value", "ratio") if src_d.get(k) is not None),
                0.5,
            )
            position = float(raw_pos) / 100.0 if float(raw_pos) > 1.0 else float(raw_pos)
            position = max(0.0, min(1.0, position))
            c_pnodes = component_port_nodes.get(component.id, {})
            n_a = c_pnodes.get("a") or c_pnodes.get("1")
            n_w = c_pnodes.get("wiper") or c_pnodes.get("2")
            n_b = c_pnodes.get("b") or c_pnodes.get("3")
            r_aw = total * position
            r_wb = total * (1.0 - position)
            if r_aw > 1e-4 and n_a and n_w and n_a != n_w:
                add_element(component, model, "R", ["a", "wiper"],
                            {"resistance": r_aw}, "_AW")
            if r_wb > 1e-4 and n_w and n_b and n_w != n_b:
                add_element(component, model, "R", ["wiper", "b"],
                            {"resistance": r_wb}, "_WB")
            continue

        if model.id == "actuator.dc_motor":
            c_pids = [pid for (cid, pid) in port_refs if cid == component.id]
            p_pos = "positive" if "positive" in c_pids else ("a" if "a" in c_pids else (c_pids[0] if len(c_pids) >= 1 else None))
            p_neg = "negative" if "negative" in c_pids else ("b" if "b" in c_pids else (c_pids[1] if len(c_pids) >= 2 else None))
            ra = max(0.1, float(values.get("armature_resistance", values.get("resistance", 12.0))))
            la = max(1e-5, float(values.get("armature_inductance", values.get("inductance", 1e-3))))
            kv = max(1.0, float(values.get("kv", 300.0)))
            kt = 60.0 / (2.0 * math.pi * kv)
            ke = kt
            inertia_j = max(1e-9, float(values.get("inertia", values.get("moment_of_inertia", 2.0e-6))))
            viscous_b = max(1e-9, float(values.get("damping", values.get("viscous_friction", 1.5e-5))))
            load_torque = float(values.get("load_torque", 0.0))

            n_omega = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_omega, reference=False))
            n_theta = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_theta, reference=False))
            ind_id = f"{component.id}_LA"
            _clean_ind = re.sub(r"[^A-Za-z0-9_]", "_", ind_id)
            sp_ind_name = _clean_ind if _clean_ind.upper().startswith("L") else f"L{_clean_ind}"
            settings.setdefault("_motor_nodes", {})[component.id] = {
                "omega_node": n_omega,
                "theta_node": n_theta,
                "inductor_id": ind_id,
                "ra": ra,
                "kt": kt,
                "ke": ke,
                "kv": kv,
            }
            elements.append(AnalogElement(instance_id=f"C_{component.id}_J", model_id=model.id, element_type="C", positive_node=n_omega, negative_node="0", nodes=[n_omega, "0"], parameters={"capacitance": inertia_j}))
            elements.append(AnalogElement(instance_id=f"R_{component.id}_B", model_id=model.id, element_type="R", positive_node=n_omega, negative_node="0", nodes=[n_omega, "0"], parameters={"resistance": 1.0 / viscous_b}))
            elements.append(AnalogElement(instance_id=f"C_{component.id}_TH", model_id=model.id, element_type="C", positive_node=n_theta, negative_node="0", nodes=[n_theta, "0"], parameters={"capacitance": 1.0}))
            elements.append(AnalogElement(instance_id=f"R_{component.id}_THLK", model_id=model.id, element_type="R", positive_node=n_theta, negative_node="0", nodes=[n_theta, "0"], parameters={"resistance": 1e12}))
            if analysis_type == "transient":
                elements.append(AnalogElement(instance_id=f"B_{component.id}_VEL", model_id=model.id, element_type="B", positive_node="0", negative_node=n_theta, nodes=["0", n_theta], parameters={"source_kind": "I", "expression": f"(V({n_omega}))"}))

            if p_pos and p_neg and (component.id, p_pos) in port_refs and (component.id, p_neg) in port_refs:
                na = node_names[uf.find(port_refs[(component.id, p_pos)])]
                nb = node_names[uf.find(port_refs[(component.id, p_neg)])]
                _gnd_leak("LKA", na, 1e9)
                _gnd_leak("LKB", nb, 1e9)
                if na != nb:
                    n_arm = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_arm, reference=False))
                    n_emf = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_emf, reference=False))
                    elements.append(AnalogElement(instance_id=f"R_{component.id}_RA", model_id=model.id, element_type="R", positive_node=na, negative_node=n_arm, nodes=[na, n_arm], parameters={"resistance": ra}))
                    elements.append(AnalogElement(instance_id=f"R_{component.id}_SNUB", model_id=model.id, element_type="R", positive_node=n_arm, negative_node=n_emf, nodes=[n_arm, n_emf], parameters={"resistance": 100000.0}))
                    elements.append(AnalogElement(instance_id=ind_id, model_id=model.id, element_type="L", positive_node=n_arm, negative_node=n_emf, nodes=[n_arm, n_emf], parameters={"inductance": la}))
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_EMF", model_id=model.id, element_type="B", positive_node=n_emf, negative_node=nb, nodes=[n_emf, nb], parameters={"source_kind": "V", "expression": f"({ke:.12g}*V({n_omega}))"}))
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_TRQ", model_id=model.id, element_type="B", positive_node="0", negative_node=n_omega, nodes=["0", n_omega], parameters={"source_kind": "I", "expression": f"({kt:.12g}*i({sp_ind_name})-({load_torque:.12g}))"}))
            continue

        if caps.get("servo_model"):
            r_sig = float(values.get("resistance", 10000.0))
            add_element(component, model, "R", ["signal", "gnd"], {"resistance": r_sig}, "_SIG")
            vcc_n = node_names[uf.find(port_refs[(component.id, "vcc")])]
            gnd_n = node_names[uf.find(port_refs[(component.id, "gnd")])]
            if vcc_n != gnd_n:
                add_element(component, model, "R", ["vcc", "gnd"], {"resistance": 1000.0}, "_PWR")
            continue

        if "photoresistor" in model.id or "ldr" in model.id:
            lux = max(1.0, float(values.get("illumination", values.get("lux", 500.0))))
            r_ldr = float(values.get("resistance", 10000.0 * (500.0 / lux) ** 0.7))
            p_ids = [p.id for p in component_ports.get(component.id, [])]
            if (component.id, "1") in port_refs and (component.id, "2") in port_refs:
                t_pair = ["1", "2"]
            else:
                t_pair = []
                seen_roots = set()
                for pid in p_ids:
                    if (component.id, pid) in port_refs:
                        rt = uf.find(port_refs[(component.id, pid)])
                        if rt not in seen_roots:
                            seen_roots.add(rt)
                            t_pair.append(pid)
                    if len(t_pair) == 2:
                        break
            if len(t_pair) == 2:
                add_element(component, model, "R", t_pair, {"resistance": max(50.0, r_ldr)})
            continue
        if model.id == "instrument.voltmeter":
            add_element(component, model, "R", ["positive", "negative"], {"resistance": 1e7})
            continue
        if model.id == "instrument.ammeter":
            add_element(component, model, "R", ["a", "b"], {"resistance": 1e-3})
            continue
        def _safe_r(p1: str, p2: str, r_val: float, suffix: str = ""):
            if (component.id, p1) in port_refs and (component.id, p2) in port_refs:
                n1 = node_names[uf.find(port_refs[(component.id, p1)])]
                n2 = node_names[uf.find(port_refs[(component.id, p2)])]
                if n1 != n2:
                    add_element(component, model, "R", [p1, p2], {"resistance": r_val}, suffix=suffix)

        if model.id in {"switch.spst", "switch.spdt", "switch.slide"}:
            raw_pos = values.get("position", None)
            if "closed" in component.initial_state:
                is_b_or_closed = bool(component.initial_state["closed"])
            elif "closed" in values:
                is_b_or_closed = bool(values["closed"])
            elif raw_pos is not None:
                s_pos = str(raw_pos).strip().lower()
                is_b_or_closed = s_pos in {"1", "1.0", "b", "on", "true", "closed"}
            else:
                is_b_or_closed = bool(values.get("state", False))

            if model.id == "switch.spst":
                _safe_r("a", "b", 0.01 if is_b_or_closed else 1e8)
            else:
                p_ids = [p.id for p in component_ports.get(component.id, [])]
                com_id = "common" if "common" in p_ids else ("com" if "com" in p_ids else p_ids[1])
                a_id = "a" if "a" in p_ids else p_ids[0]
                b_id = "b" if "b" in p_ids else p_ids[-1]
                pos_a = not is_b_or_closed
                _safe_r(com_id, a_id, 0.01 if pos_a else 1e8, "_A")
                _safe_r(com_id, b_id, 1e8 if pos_a else 0.01, "_B")
            continue

        if model.id == "switch.dip_4":
            avail_ports = {pid for (cid, pid) in port_refs if cid == component.id}
            for i in range(1, 5):
                sw_on = bool(component.initial_state.get(f"sw{i}", values.get(f"sw{i}", False)))
                for pa, pb in [(f"a{i}", f"b{i}"), (f"{i}a", f"{i}b"), (f"in{i}", f"out{i}"), (f"p{i}", f"p{i+4}")]:
                    if pa in avail_ports and pb in avail_ports:
                        _safe_r(pa, pb, 0.01 if sw_on else 1e8, f"_SW{i}")
                        break
            continue

        if model.id == "switch.keypad_4x4":
            ar = int(round(float(values.get("active_row", 0))))
            ac = int(round(float(values.get("active_col", 0))))
            for r_i in range(1, 5):
                if (component.id, f"r{r_i}") in port_refs:
                    _gnd_leak(f"RLK{r_i}", node_names[uf.find(port_refs[(component.id, f"r{r_i}")])], 1e7)
            for c_i in range(1, 5):
                if (component.id, f"c{c_i}") in port_refs:
                    _gnd_leak(f"CLK{c_i}", node_names[uf.find(port_refs[(component.id, f"c{c_i}")])], 1e7)
            if 1 <= ar <= 4 and 1 <= ac <= 4:
                _safe_r(f"r{ar}", f"c{ac}", 10.0, "_KEY")
            continue

        if model.id == "switch.rotary_encoder":
            pressed = bool(component.initial_state.get("pressed", values.get("pressed", False)))
            _safe_r("sw", "gnd", 0.01 if pressed else 1e8, "_SW")
            _safe_r("vcc", "gnd", 10000.0, "_PWR")
            step = int(round(float(values.get("step_position", 0)))) % 4
            quad = [(0.0, 0.0), (5.0, 0.0), (5.0, 5.0), (0.0, 5.0)][step]
            for pin_name, v_q, tag in [("clk", quad[0], "CLK"), ("dt", quad[1], "DT")]:
                if (component.id, pin_name) in port_refs and (component.id, "gnd") in port_refs:
                    np = node_names[uf.find(port_refs[(component.id, pin_name)])]
                    ng = node_names[uf.find(port_refs[(component.id, "gnd")])]
                    if np != ng:
                        n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                        elements.append(AnalogElement(instance_id=f"V_{component.id}_{tag}", model_id=model.id, element_type="V", positive_node=n_int, negative_node=ng, nodes=[n_int, ng], parameters={"voltage": v_q}))
                        elements.append(AnalogElement(instance_id=f"R_{component.id}_{tag}", model_id=model.id, element_type="R", positive_node=n_int, negative_node=np, nodes=[n_int, np], parameters={"resistance": 100.0}))
            continue

        if model.id == "display.rgb_led":
            isat = float(values.get("saturation_current", 1e-12))
            for ch_pin, n_c, tag in [("red", 1.8, "_R"), ("green", 2.3, "_G"), ("blue", 2.3, "_B")]:
                if (component.id, ch_pin) in port_refs and (component.id, "cathode") in port_refs:
                    na = node_names[uf.find(port_refs[(component.id, ch_pin)])]
                    nk = node_names[uf.find(port_refs[(component.id, "cathode")])]
                    if na != nk:
                        add_element(component, model, "D", [ch_pin, "cathode"], {"saturation_current": isat, "emission_coefficient": n_c}, suffix=tag)
            continue

        if model.id in {"audio.buzzer", "actuator.buzzer"}:
            p_ids = [p.id for p in component_ports.get(component.id, [])]
            pa = "positive" if "positive" in p_ids else p_ids[0]
            pb = "negative" if "negative" in p_ids else p_ids[1]
            _safe_r(pa, pb, float(values.get("resistance", 180.0)))
            continue

        if model.id in {"actuator.relay_5v", "switch.relay_5v"}:
            init = getattr(component, "initial_state", None) or {}
            _safe_r("vcc", "gnd", float(values.get("coil_resistance", 70.0)), "_COIL")
            _safe_r("in", "gnd", 10000.0, "_IN")
            if all((component.id, p) in port_refs for p in ("vcc", "gnd", "in", "com", "no", "nc")):
                nvcc = node_names[uf.find(port_refs[(component.id, "vcc")])]
                ngnd = node_names[uf.find(port_refs[(component.id, "gnd")])]
                nin = node_names[uf.find(port_refs[(component.id, "in")])]
                ncom = node_names[uf.find(port_refs[(component.id, "com")])]
                nno = node_names[uf.find(port_refs[(component.id, "no")])]
                nnc = node_names[uf.find(port_refs[(component.id, "nc")])]
                act_hi = (not bool(values.get("active_low", False))) and (float(values.get("active_high", 1)) > 0.5)
                v_coil = max(1.0, float(values.get("coil_voltage", 5.0)))
                v_sup = f"(V({nvcc})-V({ngnd}))"
                v_in = f"(V({nin})-V({ngnd}))"
                in_ok = f"(0.5*(1+tanh(10*({v_in}-2.0))))" if act_hi else f"(0.5*(1+tanh(10*(1.2-{v_in}))))"
                manual_ov = init.get("energized", values.get("manual_energized"))
                if manual_ov is True:
                    energized = "1.0"
                elif manual_ov is False:
                    energized = "0.0"
                else:
                    energized = f"(0.5*(1+tanh(10*({v_sup}-{0.7*v_coil:.3f})))*{in_ok})"
                if ncom != nno:
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_NO", model_id=model.id, element_type="B", positive_node=ncom, negative_node=nno, nodes=[ncom, nno], parameters={"source_kind": "I", "expression": f"((10.0*{energized}+1e-8)*(V({ncom})-V({nno})))"}))
                if ncom != nnc:
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_NC", model_id=model.id, element_type="B", positive_node=ncom, negative_node=nnc, nodes=[ncom, nnc], parameters={"source_kind": "I", "expression": f"((10.0*(1.0-{energized})+1e-8)*(V({ncom})-V({nnc})))"}))
            continue

        if model.id in {"semiconductor.opamp_ideal", "ic.opamp"} or caps.get("behavior") == "opamp":
            def _opamp_node(*cands: str, default: str | None = None) -> str | None:
                for pid in cands:
                    if (component.id, pid) in port_refs:
                        return node_names[uf.find(port_refs[(component.id, pid)])]
                return default

            np_in = _opamp_node("non_inverting", "in_pos", "in+", "vp")
            nn_in = _opamp_node("inverting", "in_neg", "in-", "vn")
            n_out = _opamp_node("output", "out")
            n_vpos = _opamp_node("positive_supply", "vcc", "v_pos", "v+")
            n_vneg = _opamp_node("negative_supply", "vee", "v_neg", "v-", "gnd", default="0")

            if n_vpos is None:
                n_vpos = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_vpos, reference=False))
                elements.append(AnalogElement(instance_id=f"V_{component.id}_DEF_VCC", model_id=model.id, element_type="V", positive_node=n_vpos, negative_node=n_vneg, nodes=[n_vpos, n_vneg], parameters={"voltage": 15.0}))

            for tag, nd in [("INP", np_in), ("INN", nn_in), ("OUT", n_out), ("VP", n_vpos), ("VN", n_vneg)]:
                if nd:
                    _gnd_leak(tag, nd, 1e9)

            gain = max(1.0, float(values.get("gain", values.get("open_loop_gain", 100000.0))))
            r_in = max(1e3, float(values.get("input_resistance", 1e12)))
            r_out = max(0.01, float(values.get("output_resistance", 10.0)))

            if np_in and nn_in and np_in != nn_in:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_RIN", model_id=model.id, element_type="R", positive_node=np_in, negative_node=nn_in, nodes=[np_in, nn_in], parameters={"resistance": r_in}))
            if n_vpos != n_vneg:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_IQ", model_id=model.id, element_type="R", positive_node=n_vpos, negative_node=n_vneg, nodes=[n_vpos, n_vneg], parameters={"resistance": 10000.0}))

            if np_in and nn_in and n_out and n_out != n_vneg:
                v_diff = f"(V({np_in})-V({nn_in}))"
                v_raw = f"(0.5*(V({n_vpos})+V({n_vneg}))+{gain}*{v_diff})"
                mid = f"(0.5*(V({n_vpos})+V({n_vneg})))"
                span = f"(0.5*sqrt((V({n_vpos})-V({n_vneg}))*(V({n_vpos})-V({n_vneg}))+1e-4))"
                v_clamped = f"({mid}+{span}*tanh(({v_raw}-{mid})/{span}))"
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_OUT", model_id=model.id, element_type="B", positive_node=n_int, negative_node="0", nodes=[n_int, "0"], parameters={"source_kind": "V", "expression": v_clamped}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=n_out, nodes=[n_int, n_out], parameters={"resistance": r_out}))
            continue

        if model.id == "semiconductor.zener_diode":
            vz = max(1.2, float(values.get("zener_voltage", values.get("breakdown_voltage", 5.1))))
            na = node_names[uf.find(port_refs[(component.id, "anode")])]
            nk = node_names[uf.find(port_refs[(component.id, "cathode")])]
            _gnd_leak("LKA", na, 1e10)
            _gnd_leak("LKK", nk, 1e10)
            if na != nk:
                v_ak = f"(V({na})-V({nk}))"
                v_ka = f"(V({nk})-V({na}))"
                i_fwd = f"(0.05*(0.5*(({v_ak}-0.68)+sqrt(({v_ak}-0.68)*({v_ak}-0.68)+0.0004))))"
                i_rev = f"(0.2*(0.5*(({v_ka}-{vz})+sqrt(({v_ka}-{vz})*({v_ka}-{vz})+0.0004))))"
                elements.append(AnalogElement(
                    instance_id=f"B_{component.id}_ZENER",
                    model_id=model.id,
                    element_type="B",
                    positive_node=na,
                    negative_node=nk,
                    nodes=[na, nk],
                    parameters={"source_kind": "I", "expression": f"({i_fwd}-{i_rev}+1e-9*{v_ak})"},
                ))
            continue

        if model.id == "semiconductor.bjt_pnp":
            nc = node_names[uf.find(port_refs[(component.id, "collector")])]
            nb = node_names[uf.find(port_refs[(component.id, "base")])]
            ne = node_names[uf.find(port_refs[(component.id, "emitter")])]
            add_element(component, model, "Q", ["collector", "base", "emitter"], {
                "polarity": "pnp",
                "saturation_current": float(values.get("saturation_current", 1e-14)),
                "forward_beta": float(values.get("forward_beta", 120.0)),
                "early_voltage": float(values.get("early_voltage", 100.0)),
            })
            if nb != ne:
                elements.append(AnalogElement(instance_id=f"C_{component.id}_CBE", model_id=model.id, element_type="C", positive_node=nb, negative_node=ne, nodes=[nb, ne], parameters={"capacitance": 2e-12}))
            if nb != nc:
                elements.append(AnalogElement(instance_id=f"C_{component.id}_CBC", model_id=model.id, element_type="C", positive_node=nb, negative_node=nc, nodes=[nb, nc], parameters={"capacitance": 2e-12}))
            continue

        if model.id == "passive.transformer":
            ratio = max(0.01, float(values.get("turns_ratio", 1.0)))
            p1 = node_names[uf.find(port_refs[(component.id, "p1")])]
            p2 = node_names[uf.find(port_refs[(component.id, "p2")])]
            s1 = node_names[uf.find(port_refs[(component.id, "s1")])]
            s2 = node_names[uf.find(port_refs[(component.id, "s2")])]
            _gnd_leak("LKP1", p1, 1e9)
            _gnd_leak("LKP2", p2, 1e9)
            _gnd_leak("LKS1", s1, 1e9)
            _gnd_leak("LKS2", s2, 1e9)
            if p1 != p2 and s1 != s2:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_MAG", model_id=model.id, element_type="R", positive_node=p1, negative_node=p2, nodes=[p1, p2], parameters={"resistance": 120.0}))
                n_sec_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_sec_int, reference=False))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_XFRM", model_id=model.id, element_type="B", positive_node=n_sec_int, negative_node=s2, nodes=[n_sec_int, s2], parameters={"source_kind": "V", "expression": f"({ratio}*(V({p1})-V({p2})))"}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_RSEC", model_id=model.id, element_type="R", positive_node=n_sec_int, negative_node=s1, nodes=[n_sec_int, s1], parameters={"resistance": 0.5}))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_REFL", model_id=model.id, element_type="B", positive_node=p1, negative_node=p2, nodes=[p1, p2], parameters={"source_kind": "I", "expression": f"({ratio}*((V({n_sec_int})-V({s1}))/0.5))"}))
            continue

        if model.id == "digital.clock":
            n_out = node_names[uf.find(port_refs[(component.id, "out")])]
            freq = max(0.1, float(values.get("frequency_hz", values.get("frequency", 1000.0))))
            v_hi = float(values.get("voltage", values.get("amplitude", 5.0)))
            if n_out != "0":
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                _t0 = float(settings.get("window_start_time", 0.0) or 0.0)
                _ph0 = (freq * _t0) % 1.0 if _t0 > 0.0 else 0.0
                _clk_sin = f"sin(6.28318530718*({freq}*time+{_ph0:.12g}))" if _t0 > 0.0 else f"sin(6.28318530718*{freq}*time)"
                expr = f"({v_hi}*0.5*(1+tanh(20*{_clk_sin})))" if analysis_type == "transient" else f"({v_hi}*0.5)"
                elements.append(AnalogElement(instance_id=f"B_{component.id}_CLK", model_id=model.id, element_type="B", positive_node=n_int, negative_node="0", nodes=[n_int, "0"], parameters={"source_kind": "V", "expression": expr}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=n_out, nodes=[n_int, n_out], parameters={"resistance": 25.0}))
            continue

        if model.id == "digital.logic_gate":
            na = node_names[uf.find(port_refs[(component.id, "a")])]
            nb = node_names[uf.find(port_refs[(component.id, "b")])]
            ny = node_names[uf.find(port_refs[(component.id, "y")])]
            gtype = str(values.get("gate_type", "AND")).upper()
            v_hi = float(values.get("voltage", 5.0))
            v_th = 0.5 * v_hi
            _gnd_leak("INA", na, 1e7)
            _gnd_leak("INB", nb, 1e7)
            if ny != "0":
                a_hi = f"(0.5*(1+tanh(20*(V({na})-{v_th}))))"
                b_hi = f"(0.5*(1+tanh(20*(V({nb})-{v_th}))))"
                if gtype == "OR":
                    logic_expr = f"({a_hi}+{b_hi}-{a_hi}*{b_hi})"
                elif gtype == "NAND":
                    logic_expr = f"(1-{a_hi}*{b_hi})"
                elif gtype == "NOR":
                    logic_expr = f"((1-{a_hi})*(1-{b_hi}))"
                elif gtype == "XOR":
                    logic_expr = f"({a_hi}*(1-{b_hi})+(1-{a_hi})*{b_hi})"
                elif gtype == "NOT":
                    logic_expr = f"(1-{a_hi})"
                else:
                    logic_expr = f"({a_hi}*{b_hi})"
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_GATE", model_id=model.id, element_type="B", positive_node=n_int, negative_node="0", nodes=[n_int, "0"], parameters={"source_kind": "V", "expression": f"({v_hi}*{logic_expr})"}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=ny, nodes=[n_int, ny], parameters={"resistance": 25.0}))
            continue

        if model.id == "digital.d_flipflop":
            nd = node_names[uf.find(port_refs[(component.id, "d")])]
            nclk = node_names[uf.find(port_refs[(component.id, "clk")])]
            nq = node_names[uf.find(port_refs[(component.id, "q")])]
            nqn = node_names[uf.find(port_refs[(component.id, "qn")])]
            v_hi = float(values.get("voltage", 5.0))
            _gnd_leak("IN0", nd, 1e7)
            _gnd_leak("IN1", nclk, 1e7)
            nm = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=nm, reference=False))
            ns = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=ns, reference=False))
            elements.append(AnalogElement(instance_id=f"C_{component.id}_CM", model_id=model.id, element_type="C", positive_node=nm, negative_node="0", nodes=[nm, "0"], parameters={"capacitance": 1e-11}))
            elements.append(AnalogElement(instance_id=f"C_{component.id}_CS", model_id=model.id, element_type="C", positive_node=ns, negative_node="0", nodes=[ns, "0"], parameters={"capacitance": 1e-11}))
            d_hi = f"(0.5*(1+tanh(20*(V({nd})-2.5))))"
            clk_hi = f"(0.5*(1+tanh(20*(V({nclk})-2.5))))"
            elements.append(AnalogElement(instance_id=f"B_{component.id}_BM", model_id=model.id, element_type="B", positive_node="0", negative_node=nm, nodes=["0", nm], parameters={"source_kind": "I", "expression": f"(0.005*(1-{clk_hi})*({d_hi}-V({nm}))-1e-11*V({nm}))"}))
            elements.append(AnalogElement(instance_id=f"B_{component.id}_BS", model_id=model.id, element_type="B", positive_node="0", negative_node=ns, nodes=["0", ns], parameters={"source_kind": "I", "expression": f"(0.005*{clk_hi}*(V({nm})-V({ns}))-1e-11*V({ns}))"}))
            q_bit = f"(0.5*(1+tanh(20*(V({ns})-0.5))))"
            for out_tag, out_node, expr_str in [("Q", nq, f"({v_hi}*{q_bit})"), ("QN", nqn, f"({v_hi}*(1-{q_bit}))")]:
                if out_node != "0":
                    n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_{out_tag}", model_id=model.id, element_type="B", positive_node=n_int, negative_node="0", nodes=[n_int, "0"], parameters={"source_kind": "V", "expression": expr_str}))
                    elements.append(AnalogElement(instance_id=f"R_{component.id}_{out_tag}R", model_id=model.id, element_type="R", positive_node=n_int, negative_node=out_node, nodes=[n_int, out_node], parameters={"resistance": 25.0}))
            continue

        if model.id in {"interface.adc", "interface.dac"}:
            p_in = "analog_in" if model.id == "interface.adc" else "digital_in"
            p_out = "digital_out" if model.id == "interface.adc" else "analog_out"
            nin = node_names[uf.find(port_refs[(component.id, p_in)])]
            nout = node_names[uf.find(port_refs[(component.id, p_out)])]
            vref = max(0.5, float(values.get("vref", 5.0)))
            bits = max(2, min(16, int(values.get("resolution_bits", 8))))
            steps = float((1 << bits) - 1)
            _gnd_leak("IN", nin, 1e7)
            if nout != "0":
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                clamped = f"(0.5*({vref}-sqrt((V({nin})-{vref})*(V({nin})-{vref})+1e-4))+0.5*sqrt(V({nin})*V({nin})+1e-4))"
                if model.id == "interface.adc":
                    q_expr = f"({clamped}-({vref}/{steps})*0.15915494*sin(6.28318530718*{steps}*({clamped})/{vref}))"
                else:
                    q_expr = clamped
                elements.append(AnalogElement(instance_id=f"B_{component.id}_CONV", model_id=model.id, element_type="B", positive_node=n_int, negative_node="0", nodes=[n_int, "0"], parameters={"source_kind": "V", "expression": q_expr}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=nout, nodes=[n_int, nout], parameters={"resistance": 15.0}))
            continue

        if model.id == "memory.ram":
            ndata = node_names[uf.find(port_refs[(component.id, "data")])]
            naddr = node_names[uf.find(port_refs[(component.id, "address")])]
            nctrl = node_names[uf.find(port_refs[(component.id, "control")])]
            _gnd_leak("ADDR", naddr, 1e7)
            _gnd_leak("CTRL", nctrl, 1e7)
            if ndata != "0":
                ncell = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=ncell, reference=False))
                elements.append(AnalogElement(instance_id=f"C_{component.id}_CELL", model_id=model.id, element_type="C", positive_node=ncell, negative_node="0", nodes=[ncell, "0"], parameters={"capacitance": 1e-10}))
                wr_en = f"(0.5*(1+tanh(20*(V({nctrl})-2.5))))"
                elements.append(AnalogElement(instance_id=f"B_{component.id}_WR", model_id=model.id, element_type="B", positive_node="0", negative_node=ncell, nodes=["0", ncell], parameters={"source_kind": "I", "expression": f"(0.02*{wr_en}*(V({ndata})-V({ncell}))-1e-11*V({ncell}))"}))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_RD", model_id=model.id, element_type="B", positive_node="0", negative_node=ndata, nodes=["0", ndata], parameters={"source_kind": "I", "expression": f"(0.02*(1-{wr_en})*(V({ncell})-V({ndata})))"}))
            continue

        if model.id == "communication.uart":
            ntx = node_names[uf.find(port_refs[(component.id, "tx")])]
            nrx = node_names[uf.find(port_refs[(component.id, "rx")])]
            ngnd = node_names[uf.find(port_refs[(component.id, "gnd")])]
            for tag, pn in [("TXLK", ntx), ("RXLK", nrx), ("GNDLK", ngnd)]:
                _gnd_leak(tag, pn, 1e9)
            baud = max(300.0, float(values.get("baud_rate", 9600.0)))
            v_hi = float(values.get("voltage", 3.3))
            if nrx != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_RX", model_id=model.id, element_type="R", positive_node=nrx, negative_node=ngnd, nodes=[nrx, ngnd], parameters={"resistance": 1e5}))
            if ntx != ngnd:
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                _t0 = float(settings.get("window_start_time", 0.0) or 0.0)
                _ph_s = ((baud / 10.0) * _t0) % 1.0 if _t0 > 0.0 else 0.0
                _ph_f = (baud * _t0) % 1.0 if _t0 > 0.0 else 0.0
                _sin_s = f"sin(6.28318530718*({baud/10.0}*time+{_ph_s:.12g}))" if _t0 > 0.0 else f"sin(6.28318530718*{baud/10.0}*time)"
                _cos_f = f"cos(6.28318530718*({baud}*time+{_ph_f:.12g}))" if _t0 > 0.0 else f"cos(6.28318530718*{baud}*time)"
                tx_expr = f"({v_hi}*(1-0.5*(1+tanh(20*{_sin_s}))*0.5*(1+tanh(20*{_cos_f}))))" if analysis_type == "transient" else str(v_hi)
                elements.append(AnalogElement(instance_id=f"B_{component.id}_TX", model_id=model.id, element_type="B", positive_node=n_int, negative_node=ngnd, nodes=[n_int, ngnd], parameters={"source_kind": "V", "expression": tx_expr}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_TXR", model_id=model.id, element_type="R", positive_node=n_int, negative_node=ntx, nodes=[n_int, ntx], parameters={"resistance": 33.0}))
            continue

        if model.id == "rf.antenna":
            nfeed = node_names[uf.find(port_refs[(component.id, "feed")])]
            ngnd = node_names[uf.find(port_refs[(component.id, "ground")])]
            _gnd_leak("GNDLK", ngnd, 1e9)
            z0 = max(1.0, float(values.get("impedance", 50.0)))
            if nfeed != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_Z0", model_id=model.id, element_type="R", positive_node=nfeed, negative_node=ngnd, nodes=[nfeed, ngnd], parameters={"resistance": z0}))
            continue

        if model.id in {"sensor.distance", "sensor.temperature", "sensor.light", "sensor.analog"}:
            nsup = node_names[uf.find(port_refs[(component.id, "supply")])]
            ngnd = node_names[uf.find(port_refs[(component.id, "ground")])]
            nout = node_names[uf.find(port_refs[(component.id, "output")])]
            _gnd_leak("GNDLK", ngnd, 1e9)
            if nsup != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_IQ", model_id=model.id, element_type="R", positive_node=nsup, negative_node=ngnd, nodes=[nsup, ngnd], parameters={"resistance": 120.0}))
            if model.id == "sensor.distance":
                ratio = max(0.0, min(1.0, float(values.get("distance_cm", 25.0)) / 400.0))
            elif model.id == "sensor.temperature":
                ratio = max(0.0, min(1.0, (float(values.get("temperature_c", 25.0)) + 40.0) / 165.0))
            elif model.id == "sensor.light":
                ratio = max(0.0, min(1.0, float(values.get("illumination", values.get("lux", 500.0))) / 1000.0))
            else:
                ratio = max(0.0, min(1.0, float(values.get("output_ratio", 0.5))))
            if nout != ngnd:
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_SENS", model_id=model.id, element_type="B", positive_node=n_int, negative_node=ngnd, nodes=[n_int, ngnd], parameters={"source_kind": "V", "expression": f"((V({nsup})-V({ngnd}))*{ratio:.6f})"}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=nout, nodes=[n_int, nout], parameters={"resistance": 100.0}))
            continue

        if model.id in {"actuator.servo", "actuator.servo_motor"}:
            def _find_node(*cands):
                for pid in cands:
                    if (component.id, pid) in port_refs:
                        return node_names[uf.find(port_refs[(component.id, pid)])]
                return None
            npwr = _find_node("power", "vcc", "5v", "pos")
            ngnd = _find_node("ground", "gnd", "neg")
            nsig = _find_node("signal", "sig", "pwm", "in")
            if ngnd:
                _gnd_leak("GNDLK", ngnd, 1e9)
            if npwr and ngnd and npwr != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_PWR", model_id=model.id, element_type="R", positive_node=npwr, negative_node=ngnd, nodes=[npwr, ngnd], parameters={"resistance": 250.0}))
            if nsig and ngnd and nsig != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_SIG", model_id=model.id, element_type="R", positive_node=nsig, negative_node=ngnd, nodes=[nsig, ngnd], parameters={"resistance": 10000.0}))
            continue

        if model.id in {"actuator.stepper", "actuator.stepper_motor"}:
            r_coil = max(0.5, float(values.get("coil_resistance", 10.0)))
            l_coil = max(1e-5, float(values.get("coil_inductance", 0.005)))
            c_pids = [pid for (cid, pid) in port_refs if cid == component.id]
            def _pick(cands, fallback_idx):
                for pid in cands:
                    if (component.id, pid) in port_refs:
                        return pid
                return c_pids[fallback_idx] if fallback_idx < len(c_pids) else None
            pairs = [
                ("A", _pick(["a1", "a+", "a_plus", "1a", "in1"], 0), _pick(["a2", "a-", "a_minus", "1b", "in2"], 1)),
                ("B", _pick(["b1", "b+", "b_plus", "2a", "in3"], 2), _pick(["b2", "b-", "b_minus", "2b", "in4"], 3)),
            ]
            for phase, p_pos, p_neg in pairs:
                if not p_pos or not p_neg:
                    continue
                na = node_names[uf.find(port_refs[(component.id, p_pos)])]
                nb = node_names[uf.find(port_refs[(component.id, p_neg)])]
                _gnd_leak(f"LK{phase}1", na, 1e9)
                _gnd_leak(f"LK{phase}2", nb, 1e9)
                if na != nb:
                    n_mid = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_mid, reference=False))
                    elements.append(AnalogElement(instance_id=f"R_{component.id}_{phase}", model_id=model.id, element_type="R", positive_node=na, negative_node=n_mid, nodes=[na, n_mid], parameters={"resistance": r_coil}))
                    elements.append(AnalogElement(instance_id=f"L_{component.id}_{phase}", model_id=model.id, element_type="L", positive_node=n_mid, negative_node=nb, nodes=[n_mid, nb], parameters={"inductance": l_coil}))
                    elements.append(AnalogElement(instance_id=f"R_{component.id}_{phase}_SNUB", model_id=model.id, element_type="R", positive_node=n_mid, negative_node=nb, nodes=[n_mid, nb], parameters={"resistance": 120.0}))
            continue

        if model.id in {"semiconductor.mosfet_n", "semiconductor.mosfet_p"}:
            is_pmos = model.id == "semiconductor.mosfet_p"
            vto = float(values.get("vto", -2.0 if is_pmos else 2.0))
            kp = max(1e-6, float(values.get("kp", 0.02)))
            nd = node_names[uf.find(port_refs[(component.id, "drain")])]
            ng = node_names[uf.find(port_refs[(component.id, "gate")])]
            ns = node_names[uf.find(port_refs[(component.id, "source")])]
            _gnd_leak("LKD", nd, 1e9)
            _gnd_leak("LKG", ng, 1e9)
            _gnd_leak("LKS", ns, 1e9)
            if nd != ns:
                if not is_pmos:
                    vgs = f"(V({ng})-V({ns}))"
                    vov = f"(0.5*(({vgs}-{vto})+sqrt(({vgs}-{vto})*({vgs}-{vto})+0.0025)))"
                    vds = f"(V({nd})-V({ns}))"
                    ids = f"({kp}*{vov}*{vov}*tanh(2.0*{vds})+1e-9*{vds})"
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_MOS", model_id=model.id, element_type="B", positive_node=nd, negative_node=ns, nodes=[nd, ns], parameters={"source_kind": "I", "expression": ids}))
                else:
                    vsg = f"(V({ns})-V({ng}))"
                    vtp = abs(vto)
                    vov = f"(0.5*(({vsg}-{vtp})+sqrt(({vsg}-{vtp})*({vsg}-{vtp})+0.0025)))"
                    vsd = f"(V({ns})-V({nd}))"
                    isd = f"({kp}*{vov}*{vov}*tanh(2.0*{vsd})+1e-9*{vsd})"
                    elements.append(AnalogElement(instance_id=f"B_{component.id}_MOS", model_id=model.id, element_type="B", positive_node=ns, negative_node=nd, nodes=[ns, nd], parameters={"source_kind": "I", "expression": isd}))
            continue

        if model.id == "sensor.photodiode":
            na = node_names[uf.find(port_refs[(component.id, "anode")])]
            nk = node_names[uf.find(port_refs[(component.id, "cathode")])]
            iph = max(0.0, float(values.get("photocurrent", 1e-5)))
            add_element(component, model, "D", ["anode", "cathode"], {
                "saturation_current": float(values.get("saturation_current", 1e-12)),
                "emission_coefficient": float(values.get("emission_coefficient", 1.2)),
            }, "_D")
            if na != nk and iph > 0:
                elements.append(AnalogElement(instance_id=f"I_{component.id}_PH", model_id=model.id, element_type="I", positive_node=nk, negative_node=na, nodes=[nk, na], parameters={"current": iph}))
            continue

        if model.id == "timer.ne555":
            nvcc = node_names[uf.find(port_refs[(component.id, "vcc")])]
            ngnd = node_names[uf.find(port_refs[(component.id, "ground")])]
            nout = node_names[uf.find(port_refs[(component.id, "output")])]
            ntrig = node_names[uf.find(port_refs[(component.id, "trigger")])]
            nthr = node_names[uf.find(port_refs[(component.id, "threshold")])]
            nrst = node_names[uf.find(port_refs[(component.id, "reset")])]
            _gnd_leak("GNDLK", ngnd, 1e9)
            if nvcc != ngnd:
                elements.append(AnalogElement(instance_id=f"R_{component.id}_DIV1", model_id=model.id, element_type="R", positive_node=nvcc, negative_node=ngnd, nodes=[nvcc, ngnd], parameters={"resistance": 15000.0}))
            if nout != ngnd:
                v_sup = f"(V({nvcc})-V({ngnd}))"
                rst_ok = f"(0.5*(1+tanh(20*(V({nrst})-V({ngnd})-0.7))))"
                trig_low = f"(0.5*(1+tanh(20*(0.333*{v_sup}-(V({ntrig})-V({ngnd}))))))"
                thr_low = f"(0.5*(1+tanh(20*(0.667*{v_sup}-(V({nthr})-V({ngnd}))))))"
                out_expr = f"({v_sup}*{rst_ok}*(1-(1-{trig_low})*(1-{thr_low})))"
                n_int = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_int, reference=False))
                elements.append(AnalogElement(instance_id=f"B_{component.id}_OUT", model_id=model.id, element_type="B", positive_node=n_int, negative_node=ngnd, nodes=[n_int, ngnd], parameters={"source_kind": "V", "expression": out_expr}))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_ROUT", model_id=model.id, element_type="R", positive_node=n_int, negative_node=nout, nodes=[n_int, nout], parameters={"resistance": 25.0}))
            continue

        if model.id == "actuator.solenoid" or str(caps.get("spice_element", "")).upper() == "RL":
            r_coil = max(0.1, float(values.get("resistance", 12.0)))
            l_coil = max(1e-6, float(values.get("inductance", 0.015)))
            na = node_names[uf.find(port_refs[(component.id, "positive")])]
            nb = node_names[uf.find(port_refs[(component.id, "negative")])]
            if na != nb:
                n_mid = f"n{next_node}"; next_node += 1; extra_nodes.append(AnalogNode(id=n_mid, reference=False))
                elements.append(AnalogElement(instance_id=f"R_{component.id}_COIL", model_id=model.id, element_type="R", positive_node=na, negative_node=n_mid, nodes=[na, n_mid], parameters={"resistance": r_coil}))
                elements.append(AnalogElement(instance_id=f"L_{component.id}_COIL", model_id=model.id, element_type="L", positive_node=n_mid, negative_node=nb, nodes=[n_mid, nb], parameters={"inductance": l_coil}))
            continue

        if model.id == "source.force":
            f_val = float(values.get("force", 1.0))
            add_element(component, model, "V", ["a", "b"], {"voltage": f_val})
            continue

        if model.id == "sensor.flex":
            ang = max(0.0, float(values.get("bend_angle", 0.0)))
            r_flat = float(values.get("r_flat", 25000.0))
            r_bent = float(values.get("r_bent", 100000.0))
            r_val = r_flat + (r_bent - r_flat) * min(ang / 90.0, 1.5)
            add_element(component, model, "R", ["1", "2"], {"resistance": max(100.0, r_val)})
            continue

        if model.id == "sensor.force_fsr":
            f_n = max(0.0, float(values.get("force_n", 0.0)))
            r_nl = float(values.get("r_no_load", 1e7))
            r_val = r_nl if f_n <= 0.01 else max(200.0, 10000.0 / f_n)
            add_element(component, model, "R", ["1", "2"], {"resistance": r_val})
            continue

        if model.id in {"sensor.ntc_thermistor", "sensor.thermistor"}:
            t_c = float(values.get("temperature_c", values.get("temperature", 25.0)))
            r25 = float(values.get("r25", values.get("resistance_25", 10000.0)))
            beta = float(values.get("beta", 3950.0))
            r_val = r25 * math.exp(beta * (1.0 / (t_c + 273.15) - 1.0 / 298.15))
            add_element(component, model, "R", ["1", "2"], {"resistance": max(10.0, r_val)})
            continue

        # Provide sensible defaults when passive/source values are omitted
        if values.get("capacitance") is None and "capacitor" in model.id:
            values = {**values, "capacitance": 1e-6}
        if values.get("inductance") is None and "inductor" in model.id:
            values = {**values, "inductance": 1e-3}
        if values.get("voltage") is None and model.id == "source.voltage_ideal":
            values = {**values, "voltage": 5.0}
        if values.get("current") is None and model.id == "source.current_ideal":
            values = {**values, "current": 0.02}

        if "spice_terminals" not in caps:
            p_ids = [p.id for p in component_ports.get(component.id, [])]
            gnd_cand = next((g for g in ("gnd", "ground", "gnd1", "dgnd", "agnd", "negative") if g in p_ids), None)
            vcc_cand = next((v for v in ("vcc", "vdd", "5v", "3v3", "vin", "positive") if v in p_ids), None)
            if vcc_cand and gnd_cand:
                _safe_r(vcc_cand, gnd_cand, 1000.0, "_PWR")
            for pid in p_ids:
                if (component.id, pid) in port_refs:
                    _gnd_leak(f"LK_{pid.upper()}", node_names[uf.find(port_refs[(component.id, pid)])], 1e8)
            continue

        terminals = caps["spice_terminals"]
        params = {}
        if caps.get("spice_diode_model"):
            for key in ("saturation_current", "emission_coefficient"):
                if key not in values:
                    raise ValueError(f"Missing {key} on {component.id}")
                params[key] = values[key]
        elif caps.get("spice_bjt_model"):
            for key in ("saturation_current", "forward_beta", "early_voltage"):
                if key not in values:
                    raise ValueError(f"Missing {key} on {component.id}")
                params[key] = values[key]
        elif caps.get("spice_parameter"):
            key = caps["spice_parameter"]
            if key not in values:
                raise ValueError(f"Missing {key} on {component.id}")
            params[key] = values[key]
        else:
            inferred_key = {
                "R": "resistance",
                "V": "voltage",
                "I": "current",
                "C": "capacitance",
                "L": "inductance",
            }.get(str(caps["spice_element"]).upper())
            if inferred_key:
                if inferred_key not in values:
                    raise ValueError(f"Missing {inferred_key} on {component.id}")
                params[inferred_key] = values[inferred_key]

        add_element(component, model, caps["spice_element"], terminals, params)

    if not elements:
        raise ValueError("No supported analog elements were found.")

    # Prevent ngspice singular-matrix / parallel-V fatal errors when switches merge supply nets
    seen_v_pairs: set[frozenset[str]] = set()
    sanitized_elements: list[AnalogElement] = []
    for el in elements:
        if el.element_type.upper() == "V":
            p_nd, n_nd = el.positive_node, el.negative_node
            if p_nd == n_nd:
                continue
            pair = frozenset((p_nd, n_nd))
            if pair in seen_v_pairs:
                n_dec = f"n{next_node}"
                next_node += 1
                extra_nodes.append(AnalogNode(id=n_dec, reference=False))
                sanitized_elements.append(
                    AnalogElement(
                        instance_id=el.instance_id,
                        model_id=el.model_id,
                        element_type="V",
                        positive_node=n_dec,
                        negative_node=n_nd,
                        nodes=[n_dec, n_nd],
                        parameters=dict(el.parameters or {}),
                    )
                )
                sanitized_elements.append(
                    AnalogElement(
                        instance_id=f"R_{el.instance_id}_DEC",
                        model_id=el.model_id,
                        element_type="R",
                        positive_node=n_dec,
                        negative_node=p_nd,
                        nodes=[n_dec, p_nd],
                        parameters={"resistance": 0.25},
                    )
                )
                continue
            seen_v_pairs.add(pair)
        sanitized_elements.append(el)
    elements = sanitized_elements

    # Decoupled tmax (solver dynamics) vs tstep (wrdata sampling) for transient accuracy
    if analysis_type == "transient":
        stop_t = float(settings.get("stop_time", 0.1))
        start_t = float(settings.get("start_time", 0.0))
        span_t = max(stop_t - start_t, 1e-6)
        if settings.get("_is_probe"):
            _min_probe = min(5e-4, span_t / 8.0)
            settings["time_step"] = max(1e-9, min(span_t, float(f"{max(span_t / 20.0, _min_probe):.6g}")))
            settings["max_time_step"] = max(1e-9, min(span_t, float(f"{max(span_t / 16.0, _min_probe):.6g}")))
        else:
            min_switch_per = None
            for el in elements:
                p = el.parameters or {}
                if "period" in p and float(p["period"]) > 0:
                    per = float(p["period"])
                    min_switch_per = per if min_switch_per is None else min(min_switch_per, per)
                elif "pwl" in p and len(p["pwl"]) >= 2:
                    pts = p["pwl"]
                    diffs = [
                        pts[i][0] - pts[i - 1][0]
                        for i in range(1, len(pts))
                        if (pts[i][0] - pts[i - 1][0]) > min(2e-4, span_t / 100.0) and abs(pts[i][1] - pts[i - 1][1]) > 0.1
                    ]
                    if diffs:
                        cand = min(diffs) * 2.0
                        min_switch_per = cand if min_switch_per is None else min(min_switch_per, cand)
                elif el.model_id in {"digital.clock", "source.clock"}:
                    comp_p = parameter_values.get(el.instance_id.removeprefix("B_").removesuffix("_CLK"), {})
                    freq = float(comp_p.get("frequency_hz", comp_p.get("frequency", 1000.0)))
                    if freq > 0:
                        per = 1.0 / freq
                        min_switch_per = per if min_switch_per is None else min(min_switch_per, per)

            # Estimate minimum passive reactive time constant (RC or L/R)
            node_r_min: dict[str, float] = {}
            for el in elements:
                if el.element_type.upper() == "R":
                    r_val = float((el.parameters or {}).get("resistance", 0.0))
                    if 0.0 < r_val < 1e7:
                        for nd in (el.positive_node, el.negative_node):
                            if nd != "0":
                                node_r_min[nd] = min(node_r_min.get(nd, r_val), r_val)
            min_tau_reactive = None
            for el in elements:
                et = el.element_type.upper()
                p = el.parameters or {}
                if et == "C":
                    c_val = float(p.get("capacitance", 0.0))
                    if c_val >= 1e-9:
                        r_eff = min(
                            (node_r_min[nd] for nd in (el.positive_node, el.negative_node) if nd in node_r_min),
                            default=1000.0,
                        )
                        tau = r_eff * c_val
                        min_tau_reactive = tau if min_tau_reactive is None else min(min_tau_reactive, tau)
                elif et == "L":
                    l_val = float(p.get("inductance", 0.0))
                    if l_val > 0.0:
                        r_eff = min(
                            (node_r_min[nd] for nd in (el.positive_node, el.negative_node) if nd in node_r_min),
                            default=10.0,
                        )
                        tau = l_val / max(r_eff, 0.1)
                        min_tau_reactive = tau if min_tau_reactive is None else min(min_tau_reactive, tau)

            tstep_candidates = [span_t / 20.0]
            if min_switch_per is not None:
                tstep_candidates.append(min_switch_per / 8.0)
            target_tstep = max(min(6e-4, span_t / 8.0), span_t / 200.0, min(tstep_candidates))
            cur_step = float(settings.get("time_step", span_t / 20.0))
            final_tstep = max(1e-9, min(span_t, float(f"{min(cur_step, target_tstep):.8g}")))
            settings["time_step"] = final_tstep

            tmax_candidates = [span_t / 20.0, final_tstep]
            if min_switch_per is not None:
                tmax_candidates.append(min_switch_per / 12.0)
            if min_tau_reactive is not None:
                tmax_candidates.append(max(min(5e-4, span_t / 24.0), min_tau_reactive / 6.0))
            _base_tmax_floor = 1.5e-4 if (min_switch_per is not None and min_switch_per < 4e-3) else 5e-4
            tmax_floor = min(_base_tmax_floor, span_t / 24.0)
            target_tmax = max(tmax_floor, span_t / 240.0, min(tmax_candidates))
            cur_max = float(settings.get("max_time_step", final_tstep))
            settings["max_time_step"] = max(1e-9, min(span_t, float(f"{min(cur_max, target_tmax):.8g}")))


        _clamped_ts = max(1e-9, min(span_t, float(settings.get("time_step", span_t / 20.0))))
        _clamped_tm = max(1e-9, min(span_t, float(settings.get("max_time_step", _clamped_ts))))
        settings["time_step"] = min(span_t, float(f"{_clamped_ts:.8g}"))
        settings["max_time_step"] = min(span_t, float(f"{_clamped_tm:.8g}"))
    if isinstance(settings.get("initial_node_voltages"), dict) and settings["initial_node_voltages"]:
        settings["_initial_node_voltages"] = dict(settings["initial_node_voltages"])
    if isinstance(settings.get("initial_branch_currents"), dict) and settings["initial_branch_currents"]:
        settings["_initial_branch_currents"] = dict(settings["initial_branch_currents"])

    settings["_component_port_nodes"] = component_port_nodes
    settings["_component_meta"] = component_meta
    if mcu_telemetry:
        settings["_mcu_telemetry"] = mcu_telemetry
    if mcu_input_nodes:
        settings["_mcu_input_nodes"] = mcu_input_nodes
    if mcu_electrical_specs:
        settings["_mcu_electrical_specs"] = mcu_electrical_specs

    def _compress_passive_topology(
        els: list[AnalogElement],
        cfg: dict,
        port_nodes_map: dict[str, dict[str, str]] | None = None,
    ) -> list[AnalogElement]:
        """Exact KCL/KVL reduction: merge parallel R/C, collapse series R chains, prune dead-end 1-pin passives."""
        protected: set[str] = {"0"}
        if port_nodes_map:
            for pm in port_nodes_map.values():
                if isinstance(pm, dict):
                    protected.update(str(n) for n in pm.values() if n)
        for k in ("_probe_target_nodes", "_initial_node_voltages"):
            val = cfg.get(k)
            if isinstance(val, dict):
                protected.update(str(n) for n in val.keys())
            elif isinstance(val, (list, tuple, set)):
                protected.update(str(n) for n in val)
        mcu_in = cfg.get("_mcu_input_nodes")
        if isinstance(mcu_in, dict):
            for pm in mcu_in.values():
                if isinstance(pm, dict):
                    protected.update(str(n) for n in pm.values())
        mot_nodes = cfg.get("_motor_nodes")
        if isinstance(mot_nodes, dict):
            for mm in mot_nodes.values():
                if isinstance(mm, dict):
                    for nk in ("omega_node", "theta_node"):
                        if mm.get(nk):
                            protected.add(str(mm[nk]))

        for el in els:
            et = el.element_type.upper()
            if et not in {"R", "C"} or el.parameters.get("spice_expr") or el.parameters.get("spice_line"):
                protected.update(el.nodes or [])
                protected.add(el.positive_node)
                protected.add(el.negative_node)
            if et == "B":
                txt = str(el.parameters.get("expression") or el.parameters.get("spice_line") or "")
                for m in re.finditer(r"\bV\(([^)]+)\)", txt):
                    protected.add(m.group(1).strip())
                if el.parameters.get("spice_line"):
                    for m in re.finditer(r"\[([^\]]+)\]", txt):
                        protected.update(m.group(1).split())

        # 1. Parallel R and parallel C merging on identical (u, v) pairs
        merged: list[AnalogElement] = []
        par_r: dict[tuple[str, str], list[AnalogElement]] = {}
        par_c: dict[tuple[str, str], list[AnalogElement]] = {}
        for el in els:
            et = el.element_type.upper()
            if et == "R" and len(el.nodes) == 2 and el.nodes[0] != el.nodes[1] and not el.parameters.get("spice_expr"):
                pair = tuple(sorted((el.nodes[0], el.nodes[1])))
                par_r.setdefault(pair, []).append(el)
            elif et == "C" and len(el.nodes) == 2 and el.nodes[0] != el.nodes[1] and not el.parameters.get("spice_expr"):
                pair = tuple(sorted((el.nodes[0], el.nodes[1])))
                par_c.setdefault(pair, []).append(el)
            else:
                merged.append(el)

        for (u, v), grp in par_r.items():
            if len(grp) == 1:
                merged.append(grp[0])
            else:
                g_tot = sum(1.0 / max(float(e.parameters["resistance"]), 1e-9) for e in grp)
                r_eq = 1.0 / max(g_tot, 1e-18)
                base = grp[0]
                merged.append(AnalogElement(
                    instance_id=base.instance_id,
                    model_id=base.model_id,
                    element_type="R",
                    positive_node=u,
                    negative_node=v,
                    nodes=[u, v],
                    parameters={"resistance": r_eq},
                ))

        for (u, v), grp in par_c.items():
            if len(grp) == 1:
                merged.append(grp[0])
            else:
                c_eq = sum(float(e.parameters["capacitance"]) for e in grp)
                base = grp[0]
                merged.append(AnalogElement(
                    instance_id=base.instance_id,
                    model_id=base.model_id,
                    element_type="C",
                    positive_node=u,
                    negative_node=v,
                    nodes=[u, v],
                    parameters={"capacitance": c_eq},
                ))

        # 2. Iterative series R collapse & dead-end 1-terminal pruning
        changed = True
        cur_els = merged
        while changed:
            changed = False
            deg: dict[str, list[int]] = {}
            for idx, el in enumerate(cur_els):
                for nd in set(el.nodes):
                    deg.setdefault(nd, []).append(idx)

            remove_idx: set[int] = set()
            add_els: list[AnalogElement] = []

            for nd, inc in deg.items():
                if nd in protected:
                    continue
                if len(inc) == 1:
                    el = cur_els[inc[0]]
                    if el.element_type.upper() in {"R", "C"} and not el.parameters.get("spice_expr"):
                        remove_idx.add(inc[0])
                        changed = True
                        break
                elif len(inc) == 2 and inc[0] != inc[1]:
                    e1, e2 = cur_els[inc[0]], cur_els[inc[1]]
                    if (
                        e1.element_type.upper() == "R"
                        and e2.element_type.upper() == "R"
                        and not e1.parameters.get("spice_expr")
                        and not e2.parameters.get("spice_expr")
                    ):
                        other1 = e1.nodes[1] if e1.nodes[0] == nd else e1.nodes[0]
                        other2 = e2.nodes[1] if e2.nodes[0] == nd else e2.nodes[0]
                        if other1 != nd and other2 != nd and other1 != other2:
                            r_sum = float(e1.parameters["resistance"]) + float(e2.parameters["resistance"])
                            remove_idx.update(inc)
                            add_els.append(AnalogElement(
                                instance_id=e1.instance_id,
                                model_id=e1.model_id,
                                element_type="R",
                                positive_node=other1,
                                negative_node=other2,
                                nodes=[other1, other2],
                                parameters={"resistance": r_sum},
                            ))
                            changed = True
                            break

            if changed:
                cur_els = [e for i, e in enumerate(cur_els) if i not in remove_idx] + add_els

        return cur_els

    if analysis_type == "transient":
        elements = _compress_passive_topology(elements, settings, component_port_nodes)

    used_element_nodes = {"0"}
    for el in elements:
        used_element_nodes.update(el.nodes or [])
        used_element_nodes.add(el.positive_node)
        used_element_nodes.add(el.negative_node)

    all_nodes = [
        AnalogNode(id=node_names[root], reference=(root == reference_root))
        for root in roots
        if root == reference_root or node_names[root] in used_element_nodes
    ] + [n for n in extra_nodes if n.id in used_element_nodes]

    _probe_targets = set(settings.get("_probe_target_nodes") or [])
    if settings.get("_is_probe") and _probe_targets:
        transient_vectors: list[tuple[str, str, str]] = [
            (f"v({node.id})", f"node_voltage:{node.id}", "V")
            for node in all_nodes
            if not node.reference and node.id in _probe_targets
        ]
        if not transient_vectors:
            transient_vectors = [
                (f"v({node.id})", f"node_voltage:{node.id}", "V")
                for node in all_nodes
                if not node.reference and not node.id.startswith("n_")
            ][:1]
    else:
        transient_vectors = [
            (f"v({node.id})", f"node_voltage:{node.id}", "V")
            for node in all_nodes
            if not node.reference and not node.id.startswith("n_")
        ]
    for el in elements:
        pfx = el.element_type.upper()
        if pfx in {"L", "V"}:
            sp_name = el.instance_id if el.instance_id.upper().startswith(pfx) else f"{pfx}{el.instance_id}"
            transient_vectors.append((f"i({sp_name})", f"branch_current:{el.instance_id}", "A"))

    return AnalogCircuitIR(
        nodes=all_nodes,
        elements=elements,
        reference_node="0",
        analysis_type=analysis_type,
        analysis_settings=settings,
        transient_vectors=transient_vectors,
    )
