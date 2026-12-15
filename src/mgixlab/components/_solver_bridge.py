from __future__ import annotations

from mgixlab.components import discover_component_bundles

_SOLVER_MODEL_ALIAS: dict[str, str] = {
    "driver.l298n": "driver.l298n_module",
    "ic.l298n": "driver.l298n_module",
    "display.lcd_16x2": "display.lcd_character",
    "sensor.distance": "sensor.ultrasonic_hcsr04",
    "sensor.hc_sr04": "sensor.ultrasonic_hcsr04",
    "actuator.servo": "actuator.servo_motor",
    "actuator.buzzer": "audio.buzzer",
    "actuator.stepper": "actuator.stepper_motor",
    "switch.pushbutton": "switch.push_button_no",
    "switch.relay_5v": "switch.relay",
    "sensor.encoder": "switch.rotary_encoder",
    "ic.timer_555": "ic.ne555",
    "ic.opamp": "semiconductor.opamp_ideal",
    "timer.ne555": "ic.ne555",
    "ic.d_flipflop": "digital.d_flipflop",
    "logic.d_flipflop": "digital.d_flipflop",
    "source.clock": "digital.clock",
    "source.dc_supply": "source.voltage_ideal",
    "source.dc_battery_9v": "source.voltage_ideal",
    "passive.electrolytic_capacitor": "passive.capacitor",
    "sensor.photoresistor": "sensor.ldr",
    "sensor.thermistor": "sensor.ntc_thermistor",
    "mcu.raspberry_pi": "mcu.raspberry_pi_pico",
}

_PORT_EQUIV_GROUPS: dict[str, list[list[str]]] = {}
for _mid, _bundle in discover_component_bundles().items():
    groups = [[p.id, *p.aliases] for p in _bundle.ports if p.aliases]
    if groups:
        _PORT_EQUIV_GROUPS[_mid] = groups
        _norm = _SOLVER_MODEL_ALIAS.get(_mid)
        if _norm and _norm not in _PORT_EQUIV_GROUPS:
            _PORT_EQUIV_GROUPS[_norm] = groups

# Add standard datasheet pin aliases for 74HCxx combinational logic ICs
for _logic_mid in ("ic.74hc00", "ic.74hc02", "ic.74hc08", "ic.74hc32", "ic.74hc86"):
    _lgroups = _PORT_EQUIV_GROUPS.setdefault(_logic_mid, [])
    for _idx in range(1, 5):
        _lgroups.extend([
            [f"a{_idx}", f"{_idx}a"],
            [f"b{_idx}", f"{_idx}b"],
            [f"y{_idx}", f"{_idx}y"],
        ])

_inv_groups = _PORT_EQUIV_GROUPS.setdefault("ic.74hc04", [])
for _idx in range(1, 7):
    _inv_groups.extend([
        [f"a{_idx}", f"{_idx}a"],
        [f"y{_idx}", f"{_idx}y"],
    ])


def normalize_solver_model_id(model_id: str) -> str:
    return _SOLVER_MODEL_ALIAS.get(model_id, model_id)


def expand_port_aliases(model_id: str, port_nodes: dict[str, str]) -> dict[str, str]:
    for k, v in list(port_nodes.items()):
        lk = k.lower()
        if lk not in port_nodes:
            port_nodes[lk] = v
    extra_keys = [
        "gnd", "ground", "trig", "trigger", "out", "output",
        "ctrl", "control", "thresh", "threshold", "disch", "discharge",
        "1", "a", "2", "wiper", "3", "b",
    ]
    groups = get_port_alias_groups(model_id, list(port_nodes.keys()) + extra_keys)
    if not groups:
        return port_nodes
    for group in groups:
        found = next(
            (port_nodes[k] for k in group if k in port_nodes),
            next((port_nodes[k.lower()] for k in group if k.lower() in port_nodes), None),
        )
        if found is not None:
            for k in group:
                port_nodes.setdefault(k, found)
                port_nodes.setdefault(k.lower(), found)
    return port_nodes


def expand_port_refs(component_models: dict, port_refs: dict[tuple[str, str], int]) -> None:
    for (comp_id, pid), ref in list(port_refs.items()):
        lpid = pid.lower()
        if (comp_id, lpid) not in port_refs:
            port_refs[(comp_id, lpid)] = ref

    for comp_id, model in list(component_models.items()):
        groups: list[list[str]] = []
        for mid_key in (model.id, normalize_solver_model_id(model.id)):
            if mid_key in _PORT_EQUIV_GROUPS:
                groups.extend(_PORT_EQUIV_GROUPS[mid_key])
        if not groups:
            continue
        for group in groups:
            found_ref = next(
                (port_refs[(comp_id, k)] for k in group if (comp_id, k) in port_refs),
                next((port_refs[(comp_id, k.lower())] for k in group if (comp_id, k.lower()) in port_refs), None),
            )
            if found_ref is not None:
                for k in group:
                    port_refs.setdefault((comp_id, k), found_ref)
                    port_refs.setdefault((comp_id, k.lower()), found_ref)


_STANDARD_TERMINAL_GROUPS: list[list[str]] = [
    ["1", "a"],
    ["2", "b"],
    ["positive", "vcc", "a", "pos"],
    ["negative", "gnd", "b", "neg"],
    ["anode", "a", "1"],
    ["cathode", "k", "c", "2"],
]


def get_port_alias_groups(model_id: str, port_ids: list[str]) -> list[list[str]]:
    groups: list[list[str]] = []
    for mid_key in (model_id, normalize_solver_model_id(model_id)):
        if mid_key in _PORT_EQUIV_GROUPS:
            groups.extend(_PORT_EQUIV_GROUPS[mid_key])

    pset = {p.lower() for p in port_ids}
    norm_id = normalize_solver_model_id(model_id)
    if norm_id == "semiconductor.opamp_ideal":
        for grp in (
            ["non_inverting", "in_pos", "in+", "vp"],
            ["inverting", "in_neg", "in-", "vn"],
            ["positive_supply", "vcc", "v_pos", "v+"],
            ["negative_supply", "vee", "v_neg", "v-"],
            ["output", "out"],
        ):
            present = [p for p in grp if p in pset]
            if len(present) > 1:
                groups.append(present)
        return groups
    if norm_id == "ic.ne555":
        for grp in (
            ["gnd", "ground"],
            ["trig", "trigger"],
            ["out", "output"],
            ["ctrl", "control"],
            ["thresh", "threshold"],
            ["disch", "discharge"],
        ):
            present = [p for p in grp if p in pset]
            if len(present) > 1:
                groups.append(present)
        return groups
    if norm_id == "passive.potentiometer":
        for grp in (["1", "a"], ["2", "wiper"], ["3", "b"]):
            present = [p for p in grp if p in pset]
            if len(present) > 1:
                groups.append(present)
        return groups
    if norm_id.startswith(("passive.", "source.", "semiconductor.", "instrument.", "sensor.")):
        for grp in _STANDARD_TERMINAL_GROUPS:
            present = [p for p in grp if p in pset]
            if len(present) > 1:
                groups.append(present)
    return groups
