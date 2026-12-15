from __future__ import annotations

from mgixlab.models.definitions import (
    ComponentModelDefinition,
    ParameterDefinition,
    PortDefinition,
)


class ComponentModelRegistry:
    """In-memory, version- and alias-aware component model registry."""

    def __init__(self):
        self._models: dict[tuple[str, str | None], ComponentModelDefinition] = {}
        self._aliases: dict[str, str] = {}

    def register(self, model: ComponentModelDefinition):
        key = (model.id, model.version)
        if key in self._models:
            raise ValueError(f"Model already registered: {key}")
        self._models[key] = model

    def upsert(self, model: ComponentModelDefinition):
        self._models.pop((model.id, model.version), None)
        self.register(model)

    def register_alias(self, alias_id: str, target_id: str):
        """Map legacy or alternate model IDs to a canonical registered model."""
        self._aliases[alias_id] = target_id

    def resolve_id(self, model_id: str | None) -> str | None:
        if model_id is None:
            return None
        seen: set[str] = set()
        current = model_id
        while current in self._aliases and current not in seen:
            seen.add(current)
            current = self._aliases[current]
        return current

    def get(self, model_id: str | None, version: str | None = None):
        if model_id is None:
            return None
        canonical_id = self.resolve_id(model_id)
        if version is not None:
            return self._models.get((canonical_id, version))
        matches = [
            model for (mid, _), model in self._models.items()
            if mid == canonical_id
        ]
        return sorted(matches, key=lambda item: item.version)[-1] if matches else None

    def all(self):
        return list(self._models.values())

    def aliases(self) -> dict[str, str]:
        return dict(self._aliases)

    def __len__(self):
        return len(self._models)


def _port(port_id, name, domain="electrical", **properties):
    return PortDefinition(
        id=port_id,
        name=name,
        domain=domain,
        properties=properties,
    )


def _parameter(
    parameter_id, unit, description, constraints=None,
    default=None, required=True,
):
    return ParameterDefinition(
        id=parameter_id,
        data_type="number",
        unit=unit,
        default=default,
        required=required,
        description=description,
        constraints=constraints or {},
    )


def _model(
    model_id, name, category, ports, parameters=None,
    analyses=None, capabilities=None, description="",
):
    return ComponentModelDefinition(
        id=model_id,
        name=name,
        category=category,
        description=description,
        ports=ports,
        parameters=parameters or [],
        supported_analyses=analyses or [],
        capabilities=capabilities or {},
    )


def create_builtin_registry():
    registry = ComponentModelRegistry()

    electrical = lambda a="a", b="b": [
        _port(a, "Terminal A"), _port(b, "Terminal B")
    ]

    # SPICE-supported passive components.
    registry.register(_model(
        "passive.resistor", "Resistor", "passive", electrical(),
        [_parameter("resistance", "ohm", "Resistance", {"minimum_exclusive": 0})],
        ["dc_operating_point", "transient"],
        {"linear": True, "spice_element": "R", "spice_terminals": ["a", "b"],
         "spice_parameter": "resistance"},
        "Ideal linear resistor.",
    ))

    registry.register(_model(
        "passive.capacitor", "Capacitor", "passive", electrical(),
        [_parameter("capacitance", "F", "Capacitance", {"minimum_exclusive": 0})],
        ["dc_operating_point", "transient"],
        {"linear": True, "spice_element": "C", "spice_terminals": ["a", "b"],
         "spice_parameter": "capacitance"},
        "Ideal electrolytic/polarized capacitor.",
    ))

    registry.register(_model(
        "passive.inductor", "Inductor", "passive", electrical(),
        [_parameter("inductance", "H", "Inductance", {"minimum_exclusive": 0})],
        ["dc_operating_point", "transient"],
        {"linear": True, "spice_element": "L", "spice_terminals": ["a", "b"],
         "spice_parameter": "inductance"},
        "Ideal inductor.",
    ))

    # Independent sources.
    registry.register(_model(
        "source.voltage_ideal", "Ideal Voltage Source", "source",
        [_port("positive", "Positive"), _port("negative", "Negative")],
        [_parameter("voltage", "V", "DC voltage")],
        ["dc_operating_point", "transient"],
        {"spice_element": "V", "spice_terminals": ["positive", "negative"],
         "spice_parameter": "voltage"},
    ))

    registry.register(_model(
        "source.current_ideal", "Ideal Current Source", "source",
        [_port("positive", "Positive"), _port("negative", "Negative")],
        [_parameter("current", "A", "DC current")],
        ["dc_operating_point", "transient"],
        {"spice_element": "I", "spice_terminals": ["positive", "negative"],
         "spice_parameter": "current"},
    ))

    # Semiconductor diode.
    registry.register(_model(
        "semiconductor.diode", "Diode", "semiconductor",
        [_port("anode", "Anode"), _port("cathode", "Cathode")],
        [
            _parameter("saturation_current", "A", "Reverse saturation current",
                       {"minimum_exclusive": 0}, 1e-14, False),
            _parameter("emission_coefficient", "", "Emission coefficient",
                       {"minimum_exclusive": 0}, 1.0, False),
        ],
        ["dc_operating_point", "transient"],
        {"spice_element": "D", "spice_terminals": ["anode", "cathode"],
         "spice_diode_model": True},
    ))

    # LED: electrically represented by a nonlinear diode model.
    registry.register(_model(
        "semiconductor.led", "LED", "semiconductor",
        [_port("anode", "Anode"), _port("cathode", "Cathode")],
        [
            _parameter(
                "saturation_current", "A", "Reverse saturation current",
                {"minimum_exclusive": 0}, 1e-20, False,
            ),
            _parameter(
                "emission_coefficient", "", "Emission coefficient",
                {"minimum_exclusive": 0}, 2.0, False,
            ),
        ],
        ["dc_operating_point", "transient"],
        {
            "spice_element": "D",
            "spice_terminals": ["anode", "cathode"],
            "spice_diode_model": True,
            "led_model": True,
        },
        "Electrical LED model using a Shockley diode approximation.",
    ))

    # Potentiometer: two resistive sections with a shared wiper.
    registry.register(_model(
        "passive.potentiometer", "Potentiometer", "passive",
        [
            _port("a", "Terminal A"),
            _port("wiper", "Wiper"),
            _port("b", "Terminal B"),
        ],
        [
            _parameter(
                "resistance", "ohm", "Total end-to-end resistance",
                {"minimum_exclusive": 0}, 10000.0, False,
            ),
            _parameter(
                "position", "", "Wiper position from A (0) to B (1)",
                {"minimum": 0, "maximum": 1}, 0.5, False,
            ),
        ],
        ["dc_operating_point", "transient"],
        {
            "spice_element": "POT",
            "spice_terminals": ["a", "wiper", "b"],
            "potentiometer_model": True,
        },
        "Ideal three-terminal potentiometer.",
    ))

    # NPN transistor: collector, base, and emitter.
    registry.register(_model(
        "semiconductor.bjt_npn", "NPN BJT", "semiconductor",
        [
            _port("collector", "Collector"),
            _port("base", "Base"),
            _port("emitter", "Emitter"),
        ],
        [
            _parameter(
                "saturation_current", "A", "Junction saturation current",
                {"minimum_exclusive": 0}, 1e-16, False,
            ),
            _parameter(
                "forward_beta", "", "Forward current gain",
                {"minimum_exclusive": 0}, 100.0, False,
            ),
            _parameter(
                "early_voltage", "V", "Forward Early voltage",
                {"minimum_exclusive": 0}, 100.0, False,
            ),
        ],
        ["dc_operating_point", "transient"],
        {
            "spice_element": "Q",
            "spice_terminals": ["collector", "base", "emitter"],
            "spice_bjt_model": "NPN",
        },
        "NPN bipolar junction transistor using an ngspice model.",
    ))

    # Switches: real interactive & SPICE-supported single-throw and double-throw switching.
    registry.register(_model(
        "switch.push_button_no", "Push Button (Normally Open)", "switch",
        [
            _port("a", "Terminal A1"),
            _port("b", "Terminal B1"),
            _port("a2", "Terminal A2 (internally tied to A1)", paired_with="a"),
            _port("b2", "Terminal B2 (internally tied to B1)", paired_with="b"),
        ],
        [
            _parameter("pressed", "", "Button state (1 = pressed/closed, 0 = released)", {"minimum": 0, "maximum": 1}, 0, False),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={
            "switch_model": "normally_open",
            "paired_terminals": {"a2": "a", "b2": "b"},
        },
        description="4-pin tactile normally-open push button.",
    ))

    registry.register(_model(
        "switch.spst", "SPST Toggle Switch", "switch",
        [
            _port("a", "Terminal A"),
            _port("b", "Terminal B"),
        ],
        [
            _parameter("closed", "", "Switch state (1 = ON/closed, 0 = OFF/open)", {"minimum": 0, "maximum": 1}, 0, False),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={
            "switch_model": "spst",
            "spice_element": "SWITCH",
            "spice_terminals": ["a", "b"],
        },
        description="Single-pole single-throw (SPST) toggle switch.",
    ))

    registry.register(_model(
        "switch.spdt", "SPDT Switch", "switch",
        [
            _port("common", "Common"),
            _port("a", "Throw A"),
            _port("b", "Throw B"),
        ],
        [
            _parameter("position", "", "Throw selection (0 = Common-A, 1 = Common-B)", {"minimum": 0, "maximum": 1}, 0, False),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={
            "switch_model": "spdt",
            "spice_element": "SPDT_SWITCH",
            "spice_terminals": ["common", "a", "b"],
        },
        description="Single-pole double-throw (SPDT) changeover switch.",
    ))

    registry.register(_model(
        "switch.slide", "Slide Switch (SPDT)", "switch",
        [
            _port("common", "Common"),
            _port("a", "Terminal A"),
            _port("b", "Terminal B"),
        ],
        [
            _parameter("position", "", "Slider position (0 = Common-A, 1 = Common-B)", {"minimum": 0, "maximum": 1}, 0, False),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={
            "switch_model": "spdt",
            "spice_element": "SPDT_SWITCH",
            "spice_terminals": ["common", "a", "b"],
        },
        description="Three-terminal SPDT slide switch routing Common to either Terminal A or Terminal B.",
    ))

    # Physical fixture: its 830 holes and internal connections are resolved by breadboard.py.
    registry.register(_model(
        "physical.breadboard_830", "830-Point Breadboard", "physical",
        [],
        analyses=["dc_operating_point", "transient"],
        capabilities={
            "domain": "electrical",
            "physical_fixture": True,
            "breadboard_layout": "830_point",
        },
        description="830-point solderless breadboard physical fixture.",
    ))

    # Electrical reference.
    registry.register(_model(
        "reference.electrical_ground", "Electrical Ground", "reference",
        [_port("gnd", "Ground", reference=True)],
        analyses=["dc_operating_point", "transient"],
        capabilities={"reference": True},
        description="Electrical reference node.",
    ))

    # Additional catalogue components.
    catalogue = [
        ("passive.transformer", "Ideal Transformer", "passive",
         [("p1", "Primary 1"), ("p2", "Primary 2"),
          ("s1", "Secondary 1"), ("s2", "Secondary 2")]),
        ("semiconductor.zener_diode", "Zener Diode", "semiconductor",
         [("anode", "Anode"), ("cathode", "Cathode")]),
        ("semiconductor.bjt_pnp", "PNP BJT", "semiconductor",
         [("collector", "Collector"), ("base", "Base"), ("emitter", "Emitter")]),
        ("sensor.analog", "Analog Sensor", "sensor",
         [("supply", "Supply"), ("ground", "Ground"), ("output", "Output")]),
        ("sensor.temperature", "Temperature Sensor", "sensor",
         [("supply", "Supply"), ("ground", "Ground"), ("output", "Output")]),
        ("sensor.light", "Light Sensor", "sensor",
         [("supply", "Supply"), ("ground", "Ground"), ("output", "Output")]),
        ("sensor.distance", "Distance Sensor", "sensor",
         [("supply", "Supply"), ("ground", "Ground"), ("output", "Output")]),
        ("actuator.servo", "Servo Motor", "actuator",
         [("power", "Power"), ("ground", "Ground"), ("signal", "Signal")]),
        ("actuator.stepper_motor", "Stepper Motor", "actuator",
         [("a1", "A1"), ("a2", "A2"), ("b1", "B1"), ("b2", "B2")]),
        ("mechanical.mass", "Mass", "mechanical",
         [("mechanical", "Mechanical Port")]),
        ("mechanical.spring", "Spring", "mechanical",
         [("a", "Port A"), ("b", "Port B")]),
        ("mechanical.damper", "Damper", "mechanical",
         [("a", "Port A"), ("b", "Port B")]),
        ("mechanical.force_source", "Force Source", "mechanical",
         [("a", "Port A"), ("b", "Port B")]),
        ("digital.logic_gate", "Logic Gate", "digital",
         [("a", "Input A"), ("b", "Input B"), ("y", "Output")]),
        ("digital.d_flipflop", "D Flip-Flop", "digital",
         [("d", "Data"), ("clk", "Clock"), ("q", "Q"), ("qn", "Not Q")]),
        ("digital.clock", "Digital Clock", "digital",
         [("out", "Output")]),
        ("interface.adc", "Analog-to-Digital Converter", "interface",
         [("analog_in", "Analog Input"), ("digital_out", "Digital Output")]),
        ("interface.dac", "Digital-to-Analog Converter", "interface",
         [("digital_in", "Digital Input"), ("analog_out", "Analog Output")]),
        ("memory.ram", "RAM", "memory",
         [("data", "Data"), ("address", "Address"), ("control", "Control")]),
        ("communication.uart", "UART Interface", "communication",
         [("tx", "Transmit"), ("rx", "Receive"), ("gnd", "Ground")]),
        ("rf.antenna", "Antenna", "rf",
         [("feed", "Feed"), ("ground", "Ground")]),
        ("instrument.voltmeter", "Voltmeter", "instrument",
         [("positive", "Positive"), ("negative", "Negative")]),
        ("instrument.ammeter", "Ammeter", "instrument",
         [("a", "Terminal A"), ("b", "Terminal B")]),
    ]

    for model_id, name, category, port_specs in catalogue:
        domain = "mechanical" if category == "mechanical" else (
            "digital" if category in ("digital", "memory", "communication") else
            "rf" if category == "rf" else "electrical"
        )
        ports = [_port(pid, pname, domain) for pid, pname in port_specs]
        _cat_analyses = (
            ["dc_operating_point", "transient"]
            if model_id in {
                "semiconductor.bjt_pnp",
                "semiconductor.zener_diode",
                "passive.transformer",
                "instrument.voltmeter",
                "actuator.stepper_motor",
            }
            else None
        )
        registry.register(_model(
            model_id, name, category, ports,
            analyses=_cat_analyses,
            description=f"{name} component model.",
            capabilities={},
        ))

    # Displays: full physical pins + shorthand/I2C ports for maximum user flexibility.
    registry.register(_model(
        "display.seven_segment", "Seven-Segment Display", "display",
        [
            _port("da", "Segment A"),
            _port("db", "Segment B"),
            _port("dc", "Segment C"),
            _port("dd", "Segment D"),
            _port("de", "Segment E"),
            _port("df", "Segment F"),
            _port("dg", "Segment G"),
            _port("dp", "Decimal Point"),
            _port("com", "Common (Bottom)"),
            _port("com_top", "Common (Top)", paired_with="com"),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "seven_segment"},
        description="10-pin 7-segment LED display with top and bottom common pins.",
    ))

    registry.register(_model(
        "display.lcd_character", "Character LCD (16x2 HD44780)", "display",
        [
            _port("gnd", "1: VSS / GND"),
            _port("vcc", "2: VDD / VCC"),
            _port("vo", "3: V0 Contrast"),
            _port("rs", "4: RS (Register Select)"),
            _port("rw", "5: R/W (Read/Write)"),
            _port("en", "6: E (Enable)"),
            _port("d0", "7: DB0"),
            _port("d1", "8: DB1"),
            _port("d2", "9: DB2"),
            _port("d3", "10: DB3"),
            _port("d4", "11: DB4"),
            _port("d5", "12: DB5"),
            _port("d6", "13: DB6"),
            _port("d7", "14: DB7"),
            _port("led_a", "15: LED+ Backlight Anode"),
            _port("led_k", "16: LED- Backlight Cathode"),
            # Shorthand & I2C backpack compatibility ports
            _port("control", "Control Bus (RS/EN Shorthand)", shorthand=True),
            _port("data", "Data Bus (D4-D7 Shorthand)", shorthand=True),
            _port("sda", "I2C SDA (Backpack)", shorthand=True),
            _port("scl", "I2C SCL (Backpack)", shorthand=True),
        ],
        analyses=["dc_operating_point", "transient"],
        capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "lcd_character"},
        description="16x2 HD44780 character LCD supporting full parallel pins, shorthand buses, and I2C.",
    ))

    # Active analog sensors, transistors, op-amp & 555 timer.
    active_models = [
        _model(
            "sensor.ldr", "Light Dependent Resistor", "sensor",
            [_port("1", "Terminal 1"), _port("2", "Terminal 2")],
            [
                _parameter("reference_resistance", "ohm", "Resistance at reference illumination", default=50000),
                _parameter("reference_illuminance", "lux", "Reference illumination", default=10),
                _parameter("illumination", "lux", "Incident illumination", default=10),
                _parameter("gamma", "", "Illumination response exponent", default=0.7),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "spice_element": "R", "spice_terminals": ["1", "2"], "behavior": "ldr"},
            description="Illumination-dependent resistor using R = Rref * (Lref/L)^gamma.",
        ),
        _model(
            "sensor.ntc_thermistor", "NTC Thermistor", "sensor",
            [_port("1", "Terminal 1"), _port("2", "Terminal 2")],
            [
                _parameter("resistance_25", "ohm", "Resistance at 25 C", default=10000),
                _parameter("beta", "K", "Beta coefficient", default=3950),
                _parameter("temperature", "degC", "Ambient temperature", default=25),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "spice_element": "R", "spice_terminals": ["1", "2"], "behavior": "ntc"},
            description="Beta-equation NTC thermistor model.",
        ),
        _model(
            "sensor.photodiode", "Photodiode", "sensor",
            [_port("anode", "Anode"), _port("cathode", "Cathode")],
            [
                _parameter("saturation_current", "A", "Diode saturation current", default=1e-12),
                _parameter("emission_coefficient", "", "Emission coefficient", default=1.0),
                _parameter("photocurrent", "A", "Illumination-generated photocurrent", default=1e-6),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavior": "photodiode"},
            description="Diode junction with illumination-generated photocurrent.",
        ),
        _model(
            "semiconductor.mosfet_n", "N-channel MOSFET", "semiconductor",
            [_port("drain", "Drain"), _port("gate", "Gate"), _port("source", "Source")],
            [
                _parameter("vto", "V", "Threshold voltage", default=2.0),
                _parameter("kp", "A/V2", "Transconductance parameter", default=0.001),
                _parameter("lambda", "1/V", "Channel-length modulation", default=0.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavior": "mosfet_n"},
            description="Three-terminal NMOS; body is internally tied to source.",
        ),
        _model(
            "semiconductor.mosfet_p", "P-channel MOSFET", "semiconductor",
            [_port("drain", "Drain"), _port("gate", "Gate"), _port("source", "Source")],
            [
                _parameter("vto", "V", "Threshold voltage magnitude", default=-2.0),
                _parameter("kp", "A/V2", "Transconductance parameter", default=0.001),
                _parameter("lambda", "1/V", "Channel-length modulation", default=0.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavior": "mosfet_p"},
            description="Three-terminal PMOS; body is internally tied to source.",
        ),
        _model(
            "semiconductor.opamp_ideal", "Operational Amplifier", "semiconductor",
            [
                _port("non_inverting", "Non-inverting input"),
                _port("inverting", "Inverting input"),
                _port("positive_supply", "Positive supply"),
                _port("negative_supply", "Negative supply"),
                _port("output", "Output"),
            ],
            [
                _parameter("gain", "", "Open-loop voltage gain", default=100000),
                _parameter("input_resistance", "ohm", "Differential input resistance", default=1e12),
                _parameter("output_resistance", "ohm", "Output resistance", default=10),
            ],
            analyses=["dc_operating_point", "transient", "ac_sweep"],
            capabilities={"domain": "analog", "behavior": "opamp"},
            description="High-gain operational amplifier with explicit supply terminals.",
        ),
        _model(
            "timer.ne555", "555 Timer", "timer",
            [
                _port("ground", "Ground"),
                _port("trigger", "Trigger"),
                _port("output", "Output"),
                _port("reset", "Reset"),
                _port("control", "Control"),
                _port("threshold", "Threshold"),
                _port("discharge", "Discharge"),
                _port("vcc", "Supply"),
            ],
            [
                _parameter("high_output", "V", "High output level", default=5),
                _parameter("low_output", "V", "Low output level", default=0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavior": "555_timer"},
            description="Eight-pin 555 timer model.",
        ),
    ]

    for model in active_models:
        registry.upsert(model)

    # Sprite & actuator models.
    sprite_models = [
        _model(
            "passive.ceramic_capacitor", "Ceramic Capacitor", "passive",
            [_port("a", "Terminal A"), _port("b", "Terminal B")],
            [_parameter("capacitance", "F", "Capacitance", {"minimum_exclusive": 0}, 1e-7)],
            ["dc_operating_point", "transient"],
            {"linear": True, "spice_element": "C", "spice_terminals": ["a", "b"], "spice_parameter": "capacitance"},
            "Non-polarized ceramic disc capacitor.",
        ),
        _model(
            "actuator.dc_motor", "DC Motor", "actuator",
            [_port("positive", "Positive"), _port("negative", "Negative")],
            [
                _parameter("resistance", "ohm", "Armature resistance", {"minimum_exclusive": 0}, 12.0),
                _parameter("inductance", "H", "Armature inductance", {"minimum_exclusive": 0}, 0.002),
            ],
            ["dc_operating_point", "transient"],
            {"spice_element": "R", "spice_terminals": ["positive", "negative"], "spice_parameter": "resistance"},
            "Brushed DC motor electrical armature model.",
        ),
        _model(
            "audio.buzzer", "Piezo Buzzer", "audio",
            [_port("positive", "Positive"), _port("negative", "Negative")],
            [_parameter("resistance", "ohm", "Coil/transducer impedance", {"minimum_exclusive": 0}, 100.0)],
            ["dc_operating_point", "transient"],
            {"spice_element": "R", "spice_terminals": ["positive", "negative"], "spice_parameter": "resistance"},
            "Active DC buzzer electrical load model.",
        ),
    ]
    for model in sprite_models:
        registry.upsert(model)

    # Microcontrollers with distinct power, ground, reference, reset, and full board pinouts.
    from mgixlab.engines.embedded.firmware import DEFAULT_FIRMWARE

    def _mcu_ports(power_pins, ground_pins, control_pins, digital_pins, analog_pins):
        ports = []
        seen: set[str] = set()

        def _add(pid, pname, role):
            if pid in seen:
                return
            seen.add(pid)
            ports.append(_port(pid, pname, "electrical", pin_role=role))

        for pid, pname in power_pins:
            _add(pid, pname, "power")
        for pid, pname in ground_pins:
            _add(pid, pname, "ground")
        for pid, pname in control_pins:
            _add(pid, pname, "control")
        for pid, pname in digital_pins:
            _add(pid, pname, "digital")
        for pid, pname in analog_pins:
            _add(pid, pname, "analog")
        return ports

    def _mcu_params(default_vcc, default_fw=DEFAULT_FIRMWARE):
        return [
            _parameter("logic_voltage", "V", "Logic high / rail voltage", {"minimum_exclusive": 0}, default_vcc),
            ParameterDefinition(
                id="firmware",
                name="Firmware Code",
                data_type="string",
                default=default_fw,
                required=False,
                description="Arduino C++ or MicroPython firmware executed on the microcontroller.",
            ),
        ]

    uno_pwm = {3, 5, 6, 9, 10, 11}
    uno_digital = [
        (f"d{i}", f"D{i}" + (" (PWM)" if i in uno_pwm else (" (RX)" if i == 0 else (" (TX)" if i == 1 else ""))))
        for i in range(0, 14)
    ] + [("sda", "SDA (A4)"), ("scl", "SCL (A5)")]
    uno_analog = [(f"a{i}", f"A{i}") for i in range(6)]

    mega_digital = (
        [(f"d{i}", f"D{i}") for i in range(0, 22)]
        + [("sda", "SDA (D20)"), ("scl", "SCL (D21)")]
    )
    mega_analog = [(f"a{i}", f"A{i}") for i in range(8)]

    nano_digital = [
        (f"d{i}", f"D{i}" + (" (PWM)" if i in uno_pwm else ""))
        for i in range(0, 14)
    ]
    nano_analog = [(f"a{i}", f"A{i}") for i in range(8)]

    esp_digital = [
        (f"gpio{i}", f"GPIO{i}")
        for i in [2, 4, 5, 12, 13, 14, 15, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35]
    ] + [("rx0", "RX0 (GPIO3)"), ("tx0", "TX0 (GPIO1)"), ("rx2", "RX2 (GPIO16)"), ("tx2", "TX2 (GPIO17)")]
    esp_analog = [("a0", "ADC0 (VP / GPIO36)"), ("vn", "VN (GPIO39)")]

    nodemcu_digital = [
        (f"gpio{i}", f"GPIO{i}")
        for i in [0, 2, 4, 5, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35]
    ] + [("rx0", "RX0"), ("tx0", "TX0"), ("clk", "CLK"), ("sd0", "SD0"), ("sd1", "SD1")]
    nodemcu_analog = [("a0", "A0 (ADC)"), ("vp", "VP"), ("vn", "VN")]

    esp32s3_digital = [
        (f"gpio{i}", f"GPIO{i}")
        for i in [
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
            15, 16, 17, 18, 19, 20, 21, 35, 36, 37, 38, 39, 40, 41, 42, 45, 46, 47, 48,
        ]
    ] + [("rx0", "RX0 (GPIO44)"), ("tx0", "TX0 (GPIO43)")]
    esp32s3_analog = [("a0", "GPIO1 / ADC1_0")]

    stm32_digital = (
        [(f"pa{i}", f"PA{i}") for i in range(16) if i not in (13, 14)]
        + [(f"pb{i}", f"PB{i}") for i in range(16) if i != 2]
        + [(f"pc{i}", f"PC{i}") for i in (13, 14, 15)]
    )

    pico_digital = [(f"gp{i}", f"GP{i}") for i in range(0, 23)] + [("gp25", "GP25 (Onboard LED)")]
    pico_analog = [("gp26", "GP26 (ADC0)"), ("gp27", "GP27 (ADC1)"), ("gp28", "GP28 (ADC2)")]

    mcu_models = [
        _model(
            "mcu.arduino_uno", "Arduino Uno", "microcontroller",
            _mcu_ports(
                power_pins=[("5v", "5V"), ("3v3", "3.3V"), ("vin", "VIN"), ("ioref", "IOREF")],
                ground_pins=[("gnd", "GND"), ("gnd1", "GND1"), ("gnd2", "GND2")],
                control_pins=[("reset", "RESET"), ("aref", "AREF")],
                digital_pins=uno_digital,
                analog_pins=uno_analog,
            ),
            _mcu_params(5.0),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "5v",
                "gnd_port": "gnd",
                "power_ports": ["5v", "3v3", "vin", "ioref"],
                "ground_ports": ["gnd", "gnd1", "gnd2"],
                "reset_ports": ["reset"],
                "clock_mhz": 16,
            },
            "ATmega328P 5V development board with distinct 5V, 3.3V, VIN, GND, RESET, and full GPIO/ADC headers.",
        ),
        _model(
            "mcu.arduino_mega", "Arduino Mega 2560", "microcontroller",
            _mcu_ports(
                power_pins=[("5v", "5V"), ("3v3", "3.3V"), ("vin", "VIN")],
                ground_pins=[("gnd", "GND"), ("gnd1", "GND1"), ("gnd2", "GND2")],
                control_pins=[("aref", "AREF")],
                digital_pins=mega_digital,
                analog_pins=mega_analog,
            ),
            _mcu_params(5.0),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "5v",
                "gnd_port": "gnd",
                "power_ports": ["5v", "3v3", "vin"],
                "ground_ports": ["gnd", "gnd1", "gnd2"],
                "clock_mhz": 16,
            },
            "ATmega2560 5V high-pin-count development board.",
        ),
        _model(
            "mcu.arduino_nano", "Arduino Nano", "microcontroller",
            _mcu_ports(
                power_pins=[("5v", "5V"), ("3v3", "3.3V"), ("vin", "VIN")],
                ground_pins=[("gnd", "GND"), ("gnd2", "GND2")],
                control_pins=[("reset", "RESET"), ("rst2", "RST2"), ("aref", "AREF")],
                digital_pins=nano_digital,
                analog_pins=nano_analog,
            ),
            _mcu_params(5.0),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "5v",
                "gnd_port": "gnd",
                "power_ports": ["5v", "3v3", "vin"],
                "ground_ports": ["gnd", "gnd2"],
                "reset_ports": ["reset", "rst2"],
                "clock_mhz": 16,
            },
            "Compact ATmega328P 5V breadboard-friendly microcontroller.",
        ),
        _model(
            "mcu.esp32", "ESP32 DevKit", "microcontroller",
            _mcu_ports(
                power_pins=[("3v3", "3V3"), ("vin", "VIN (5V)")],
                ground_pins=[("gnd", "GND"), ("gnd2", "GND2")],
                control_pins=[("en", "EN (Reset)")],
                digital_pins=esp_digital,
                analog_pins=esp_analog,
            ),
            _mcu_params(3.3, "void setup() {\n  pinMode(2, OUTPUT);\n}\n\nvoid loop() {\n  digitalWrite(2, HIGH);\n  delay(2);\n  digitalWrite(2, LOW);\n  delay(2);\n}"),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "3v3",
                "gnd_port": "gnd",
                "power_ports": ["3v3", "vin"],
                "ground_ports": ["gnd", "gnd2"],
                "reset_ports": ["en"],
                "clock_mhz": 240,
                "wifi": True,
                "ble": True,
            },
            "Dual-core 3.3V Wi-Fi & Bluetooth microcontroller with distinct 3V3, VIN, GND, EN, and GPIO headers.",
        ),
        _model(
            "mcu.esp8266", "ESP8266 / NodeMCU DevKit", "microcontroller",
            _mcu_ports(
                power_pins=[("3v3", "3V3"), ("5v", "5V (VIN)")],
                ground_pins=[("gnd", "GND"), ("gnd2", "GND2"), ("gnd3", "GND3")],
                control_pins=[("en", "EN / RST")],
                digital_pins=nodemcu_digital,
                analog_pins=nodemcu_analog,
            ),
            _mcu_params(3.3, "void setup() {\n  pinMode(2, OUTPUT);\n}\n\nvoid loop() {\n  digitalWrite(2, HIGH);\n  delay(2);\n  digitalWrite(2, LOW);\n  delay(2);\n}"),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "3v3",
                "gnd_port": "gnd",
                "power_ports": ["3v3", "5v"],
                "ground_ports": ["gnd", "gnd2", "gnd3"],
                "reset_ports": ["en"],
                "clock_mhz": 80,
                "wifi": True,
            },
            "3.3V Wi-Fi IoT microcontroller with distinct 3V3, 5V, GND, EN, and GPIO pins.",
        ),
        _model(
            "mcu.esp32_s3", "ESP32-S3", "microcontroller",
            _mcu_ports(
                power_pins=[("3v3", "3V3"), ("3v3_2", "3V3_2"), ("5v", "5V")],
                ground_pins=[("gnd", "GND"), ("gnd2", "GND2"), ("gnd3", "GND3")],
                control_pins=[("rst", "RST")],
                digital_pins=esp32s3_digital,
                analog_pins=esp32s3_analog,
            ),
            _mcu_params(3.3, "void setup() {\n  pinMode(48, OUTPUT);\n}\n\nvoid loop() {\n  digitalWrite(48, HIGH);\n  delay(2);\n  digitalWrite(48, LOW);\n  delay(2);\n}"),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "3v3",
                "gnd_port": "gnd",
                "power_ports": ["3v3", "3v3_2", "5v"],
                "ground_ports": ["gnd", "gnd2", "gnd3"],
                "reset_ports": ["rst"],
                "clock_mhz": 240,
                "wifi": True,
                "ble": True,
            },
            "Dual-core Xtensa LX7 3.3V AI/IoT microcontroller.",
        ),
        _model(
            "mcu.stm32", "STM32F1/F4 BluePill", "microcontroller",
            _mcu_ports(
                power_pins=[("3v3", "3V3"), ("3v3_2", "3V3_2"), ("5v", "5V"), ("vbat", "VBAT")],
                ground_pins=[("gnd", "GND"), ("gnd2", "GND2"), ("gnd3", "GND3")],
                control_pins=[("nrst", "NRST")],
                digital_pins=stm32_digital,
                analog_pins=[],
            ),
            _mcu_params(3.3, "void setup() {\n  pinMode(PA5, OUTPUT);\n}\n\nvoid loop() {\n  digitalWrite(PA5, HIGH);\n  delay(2);\n  digitalWrite(PA5, LOW);\n  delay(2);\n}"),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "3v3",
                "gnd_port": "gnd",
                "power_ports": ["3v3", "3v3_2", "5v", "vbat"],
                "ground_ports": ["gnd", "gnd2", "gnd3"],
                "reset_ports": ["nrst"],
                "clock_mhz": 84,
            },
            "ARM Cortex 3.3V microcontroller board with distinct 3V3, 5V, VBAT, GND, and NRST pins.",
        ),
        _model(
            "mcu.raspberry_pi_pico", "Raspberry Pi Pico", "microcontroller",
            _mcu_ports(
                power_pins=[("3v3", "3V3"), ("vbus", "VBUS (5V)"), ("vsys", "VSYS"), ("3v3_en", "3V3_EN"), ("adc_vref", "ADC_VREF")],
                ground_pins=[
                    ("gnd", "GND"), ("gnd2", "GND2"), ("gnd3", "GND3"), ("gnd4", "GND4"),
                    ("gnd5", "GND5"), ("gnd6", "GND6"), ("gnd7", "GND7"), ("agnd", "AGND"),
                ],
                control_pins=[("run", "RUN (Reset)")],
                digital_pins=pico_digital,
                analog_pins=pico_analog,
            ),
            _mcu_params(3.3, "from machine import Pin\nimport time\nled = Pin(25, Pin.OUT)\nwhile True:\n    led.value(1)\n    time.sleep_ms(2)\n    led.value(0)\n    time.sleep_ms(2)"),
            ["dc_operating_point", "transient"],
            {
                "mcu_model": True,
                "vcc_port": "3v3",
                "gnd_port": "gnd",
                "power_ports": ["3v3", "vbus", "vsys", "3v3_en", "adc_vref"],
                "ground_ports": ["gnd", "gnd2", "gnd3", "gnd4", "gnd5", "gnd6", "gnd7", "agnd"],
                "reset_ports": ["run"],
                "clock_mhz": 133,
            },
            "RP2040 dual-core ARM Cortex-M0+ 3.3V microcontroller.",
        ),
    ]
    for model in mcu_models:
        registry.upsert(model)

    # Servo motor.
    registry.upsert(_model(
        "actuator.servo_motor",
        "Micro Servo (SG90)",
        "actuator",
        [_port("vcc", "VCC"), _port("gnd", "GND"), _port("signal", "SIG")],
        [_parameter("resistance", "Ohm", "Signal input impedance", {"minimum_exclusive": 0}, 10000.0)],
        ["dc_operating_point", "transient"],
        {"spice_element": "R", "spice_terminals": ["signal", "gnd"], "spice_parameter": "resistance", "servo_model": True},
        "180-degree positional RC servo controlled by 50 Hz PWM pulses (1.0 ms to 2.0 ms).",
    ))

    # Mechanical, robotics & perfboard elements.
    mech_robotics_models = [
        _model(
            "physical.perfboard", "Perfboard (Protoboard)", "physical",
            [],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "electrical", "physical_fixture": True, "perfboard_layout": "proto_30x20"},
            "Solderable copper-pad prototyping perfboard fixture.",
        ),
        _model(
            "mechanical.joint", "Joint", "mechanical",
            [_port("a", "Body A"), _port("b", "Body B")],
            [_parameter("stiffness", "N/m", "Joint stiffness", {"minimum_exclusive": 0}, 100000.0)],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "General mechanical connection joint between two bodies.",
        ),
        _model(
            "mechanical.revolute_joint", "Revolute Joint", "mechanical",
            [_port("base", "Base"), _port("follower", "Follower")],
            [
                _parameter("angle_deg", "deg", "Initial joint angle", {}, 0.0),
                _parameter("damping", "N*m*s/rad", "Rotational damping", {"minimum": 0}, 0.05),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Single-axis rotational hinge / revolute joint.",
        ),
        _model(
            "mechanical.prismatic_joint", "Prismatic Joint", "mechanical",
            [_port("base", "Base"), _port("slider", "Slider")],
            [
                _parameter("displacement", "m", "Linear displacement", {}, 0.0),
                _parameter("max_stroke", "m", "Maximum linear stroke", {"minimum_exclusive": 0}, 0.5),
                _parameter("damping", "N*s/m", "Linear damping", {"minimum": 0}, 1.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Linear sliding prismatic joint.",
        ),
        _model(
            "mechanical.link", "Link", "mechanical",
            [_port("a", "End A"), _port("b", "End B")],
            [
                _parameter("length", "m", "Link length", {"minimum_exclusive": 0}, 0.25),
                _parameter("mass", "kg", "Link mass", {"minimum_exclusive": 0}, 0.2),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Rigid structural link between mechanical joints.",
        ),
        _model(
            "robotics.robotic_arm", "Robotic Arm (2-DOF)", "robotics",
            [
                _port("base", "Base Mount"),
                _port("joint1_pwm", "Joint 1 Signal"),
                _port("joint2_pwm", "Joint 2 Signal"),
                _port("end_effector", "End Effector"),
            ],
            [
                _parameter("l1", "m", "Upper arm length", {"minimum_exclusive": 0}, 0.25),
                _parameter("l2", "m", "Forearm length", {"minimum_exclusive": 0}, 0.20),
                _parameter("theta1_deg", "deg", "Shoulder angle", {}, 35.0),
                _parameter("theta2_deg", "deg", "Elbow angle", {}, 45.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "robotics", "multiphysics_mechanical": True},
            "Planar 2-DOF articulated robotic manipulator arm.",
        ),
        _model(
            "robotics.wheel", "Wheel", "robotics",
            [_port("axle", "Axle Shaft"), _port("ground", "Ground Contact")],
            [
                _parameter("radius", "m", "Wheel radius", {"minimum_exclusive": 0}, 0.05),
                _parameter("mass", "kg", "Wheel mass", {"minimum_exclusive": 0}, 0.15),
                _parameter("grip", "1", "Traction coefficient", {"minimum": 0}, 0.9),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "robotics", "multiphysics_mechanical": True},
            "Traction wheel converting axle rotation to linear velocity.",
        ),
        _model(
            "robotics.differential_drive", "Differential Drive", "robotics",
            [_port("left_motor", "Left Motor"), _port("right_motor", "Right Motor"), _port("chassis", "Chassis")],
            [
                _parameter("wheel_radius", "m", "Wheel radius", {"minimum_exclusive": 0}, 0.05),
                _parameter("track_width", "m", "Wheelbase track width", {"minimum_exclusive": 0}, 0.22),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "robotics", "multiphysics_mechanical": True},
            "Two-wheel differential drive kinematics unit.",
        ),
        _model(
            "robotics.chassis", "Chassis", "robotics",
            [_port("center", "Center Frame"), _port("left", "Left Mount"), _port("right", "Right Mount")],
            [
                _parameter("mass", "kg", "Chassis mass", {"minimum_exclusive": 0}, 1.5),
                _parameter("length", "m", "Chassis length", {"minimum_exclusive": 0}, 0.30),
                _parameter("width", "m", "Chassis width", {"minimum_exclusive": 0}, 0.22),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "robotics", "multiphysics_mechanical": True},
            "Mobile robot structural chassis frame.",
        ),
        _model(
            "mechanical.constraint", "Mechanical Constraint", "mechanical",
            [_port("a", "Target A"), _port("b", "Reference B")],
            [_parameter("stiffness", "N/m", "Constraint rigidity", {"minimum_exclusive": 0}, 1000000.0)],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Rigid boundary or kinematic motion constraint.",
        ),
        _model(
            "sensor.encoder", "Quadrature Encoder", "sensor",
            [
                _port("shaft", "Shaft Input"),
                _port("vcc", "VCC"),
                _port("gnd", "GND"),
                _port("out_a", "Channel A"),
                _port("out_b", "Channel B"),
            ],
            [_parameter("ppr", "pulses/rev", "Pulses per revolution", {"minimum_exclusive": 0}, 360.0)],
            ["dc_operating_point", "transient"],
            {"domain": "sensor", "multiphysics_mechanical": True},
            "Optical rotary quadrature shaft encoder.",
        ),
        _model(
            "mechanical.motor_load_coupling", "Motor-Load Coupling", "mechanical",
            [_port("motor_shaft", "Motor Shaft"), _port("load_shaft", "Load Shaft")],
            [
                _parameter("efficiency", "1", "Coupling efficiency", {"minimum_exclusive": 0, "maximum": 1.0}, 0.96),
                _parameter("stiffness", "N*m/rad", "Torsional stiffness", {"minimum_exclusive": 0}, 500.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Flexible shaft coupler linking motor armature to mechanical load.",
        ),
        _model(
            "mechanical.friction", "Friction Element", "mechanical",
            [_port("a", "Port A"), _port("b", "Port B")],
            [
                _parameter("mu_static", "1", "Static friction coeff", {"minimum": 0}, 0.4),
                _parameter("mu_kinetic", "1", "Kinetic friction coeff", {"minimum": 0}, 0.25),
                _parameter("normal_force", "N", "Normal contact force", {"minimum": 0}, 10.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Coulomb static and kinetic sliding friction element.",
        ),
        _model(
            "mechanical.gear", "Gear", "mechanical",
            [_port("shaft", "Hub Shaft"), _port("mesh", "Gear Tooth Mesh")],
            [
                _parameter("teeth", "1", "Number of teeth", {"minimum_exclusive": 4}, 24.0),
                _parameter("module", "m", "Gear tooth module", {"minimum_exclusive": 0}, 0.002),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Spur gear wheel with tooth-count pitch geometry.",
        ),
        _model(
            "mechanical.gear_train", "Gear Train", "mechanical",
            [_port("input_shaft", "Input Shaft"), _port("output_shaft", "Output Shaft")],
            [
                _parameter("ratio", "1", "Reduction ratio (N_out/N_in)", {"minimum_exclusive": 0}, 4.0),
                _parameter("efficiency", "1", "Gearbox efficiency", {"minimum_exclusive": 0, "maximum": 1.0}, 0.92),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Multi-stage speed-reducing / torque-multiplying gear train.",
        ),
        _model(
            "mechanical.rack_and_pinion", "Rack and Pinion", "mechanical",
            [_port("pinion", "Pinion Shaft"), _port("rack", "Linear Rack")],
            [
                _parameter("pitch_radius", "m", "Pinion pitch radius", {"minimum_exclusive": 0}, 0.025),
                _parameter("stroke", "m", "Rack travel stroke", {"minimum_exclusive": 0}, 0.20),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Rotary-to-linear rack and pinion actuator mechanism.",
        ),
        _model(
            "mechanical.pulley", "Pulley", "mechanical",
            [_port("shaft", "Axle Shaft"), _port("belt", "Belt Groove")],
            [_parameter("radius", "m", "Pulley pitch radius", {"minimum_exclusive": 0}, 0.04)],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Sheave pulley for belt or cable power transmission.",
        ),
        _model(
            "mechanical.belt", "Belt Drive", "mechanical",
            [_port("pulley_a", "Driver Pulley"), _port("pulley_b", "Driven Pulley")],
            [
                _parameter("ratio", "1", "Pulley speed ratio", {"minimum_exclusive": 0}, 1.5),
                _parameter("tension", "N", "Belt tension", {"minimum": 0}, 40.0),
                _parameter("efficiency", "1", "Drive efficiency", {"minimum_exclusive": 0, "maximum": 1.0}, 0.96),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Synchronous timing / V-belt power transmission link.",
        ),
        _model(
            "mechanical.shaft", "Shaft", "mechanical",
            [_port("end_a", "End A"), _port("end_b", "End B")],
            [
                _parameter("length", "m", "Shaft length", {"minimum_exclusive": 0}, 0.20),
                _parameter("torsional_stiffness", "N*m/rad", "Torsional stiffness", {"minimum_exclusive": 0}, 800.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Rotating mechanical transmission shaft.",
        ),
        _model(
            "mechanical.flywheel", "Flywheel", "mechanical",
            [_port("shaft", "Shaft Hub")],
            [
                _parameter("inertia", "kg*m^2", "Moment of inertia", {"minimum_exclusive": 0}, 0.05),
                _parameter("radius", "m", "Flywheel radius", {"minimum_exclusive": 0}, 0.10),
                _parameter("mass", "kg", "Flywheel mass", {"minimum_exclusive": 0}, 2.0),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "High-inertia rotational energy storage flywheel.",
        ),
        _model(
            "mechanical.rotational_inertia", "Rotational Inertia", "mechanical",
            [_port("shaft", "Shaft Port")],
            [_parameter("inertia", "kg*m^2", "Moment of inertia J", {"minimum_exclusive": 0}, 0.02)],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "Lumped rotational moment of inertia element.",
        ),
        _model(
            "mechanical.load", "Mechanical Load", "mechanical",
            [_port("shaft", "Drive Shaft")],
            [
                _parameter("torque_nm", "N*m", "Opposing load torque", {"minimum": 0}, 0.15),
                _parameter("damping", "N*m*s/rad", "Viscous load damping", {"minimum": 0}, 0.02),
                _parameter("inertia", "kg*m^2", "Load inertia", {"minimum_exclusive": 0}, 0.01),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "mechanical", "multiphysics_mechanical": True},
            "External mechanical torque and viscous load.",
        ),
    ]
    for model in mech_robotics_models:
        registry.upsert(model)

    # Integrated circuits (DIP-6, DIP-8, DIP-14, DIP-16, TO-220).
    ic_chip_models = [
        _model(
            "ic.ne555", "NE555 Precision Timer (DIP-8)", "ic",
            [
                _port("gnd", "1: GND"), _port("trig", "2: TRIG"), _port("out", "3: OUT"), _port("reset", "4: RESET"),
                _port("ctrl", "5: CTRL"), _port("thresh", "6: THRES"), _port("disch", "7: DISCH"), _port("vcc", "8: VCC"),
            ],
            [
                _parameter("mode", "1", "Operating mode (astable/monostable)", {}, 1.0, required=False),
                _parameter("frequency_hz", "Hz", "Output oscillation frequency", {"minimum": 0}, 10.0, required=False),
            ],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "timer"},
            "Classic 8-pin 555 precision timer and square-wave oscillator.",
        ),
        _model(
            "ic.ne556", "NE556 Dual 555 Timer (DIP-14)", "ic",
            [
                _port("disch1", "1: DISCH1"), _port("thresh1", "2: THRES1"), _port("ctrl1", "3: CTRL1"),
                _port("reset1", "4: RESET1"), _port("out1", "5: OUT1"), _port("trig1", "6: TRIG1"),
                _port("gnd", "7: GND"), _port("trig2", "8: TRIG2"), _port("out2", "9: OUT2"),
                _port("reset2", "10: RESET2"), _port("ctrl2", "11: CTRL2"), _port("thresh2", "12: THRES2"),
                _port("disch2", "13: DISCH2"), _port("vcc", "14: VCC"),
            ],
            [_parameter("frequency_hz", "Hz", "Timer oscillation frequency", {"minimum": 0}, 10.0)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "timer"},
            "Dual 555 precision timer in a 14-pin DIP package.",
        ),
        _model(
            "ic.lm358", "LM358 Dual Op-Amp (DIP-8)", "ic",
            [
                _port("out1", "1: OUT1"), _port("in1_neg", "2: IN1-"), _port("in1_pos", "3: IN1+"), _port("gnd", "4: GND"),
                _port("in2_pos", "5: IN2+"), _port("in2_neg", "6: IN2-"), _port("out2", "7: OUT2"), _port("vcc", "8: VCC"),
            ],
            [_parameter("open_loop_gain", "1", "Open-loop voltage gain", {"minimum_exclusive": 0}, 100000.0, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "opamp"},
            "Low-power dual operational amplifier.",
        ),
        _model(
            "ic.lm741", "LM741 General-Purpose Op-Amp (DIP-8)", "ic",
            [
                _port("offset_n1", "1: NULL1"), _port("in_neg", "2: IN-"), _port("in_pos", "3: IN+"), _port("v_neg", "4: V-"),
                _port("offset_n2", "5: NULL2"), _port("out", "6: OUT"), _port("v_pos", "7: V+"), _port("nc", "8: NC"),
            ],
            [_parameter("open_loop_gain", "1", "Open-loop voltage gain", {"minimum_exclusive": 0}, 200000.0, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "opamp"},
            "Industry-standard single operational amplifier.",
        ),
        _model(
            "ic.tl072", "TL072 JFET-Input Dual Op-Amp (DIP-8)", "ic",
            [
                _port("out1", "1: OUT1"), _port("in1_neg", "2: IN1-"), _port("in1_pos", "3: IN1+"), _port("v_neg", "4: V-"),
                _port("in2_pos", "5: IN2+"), _port("in2_neg", "6: IN2-"), _port("out2", "7: OUT2"), _port("v_pos", "8: V+"),
            ],
            [_parameter("open_loop_gain", "1", "Open-loop gain", {"minimum_exclusive": 0}, 200000.0, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "opamp"},
            "Low-noise high-slew-rate JFET dual operational amplifier.",
        ),
        _model(
            "ic.lm393", "LM393 Dual Voltage Comparator (DIP-8)", "ic",
            [
                _port("out1", "1: OUT1"), _port("in1_neg", "2: IN1-"), _port("in1_pos", "3: IN1+"), _port("gnd", "4: GND"),
                _port("in2_pos", "5: IN2+"), _port("in2_neg", "6: IN2-"), _port("out2", "7: OUT2"), _port("vcc", "8: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "comparator"},
            "Dual differential open-collector voltage comparator.",
        ),
        _model(
            "ic.lm7805", "LM7805 +5V Voltage Regulator (TO-220)", "ic",
            [_port("vin", "1: IN"), _port("gnd", "2: GND"), _port("vout", "3: OUT")],
            [_parameter("vout_target", "V", "Regulated output voltage", {"minimum_exclusive": 0}, 5.0, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "regulator"},
            "Fixed +5V 1A linear positive voltage regulator.",
        ),
        _model(
            "ic.lm317", "LM317 Adjustable Regulator (TO-220)", "ic",
            [_port("adj", "1: ADJ"), _port("vout", "2: OUT"), _port("vin", "3: IN")],
            [_parameter("vout_target", "V", "Configured output voltage", {"minimum_exclusive": 0}, 3.3, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "regulator"},
            "1.25V to 37V adjustable 3-terminal linear voltage regulator.",
        ),
        _model(
            "ic.ams1117_3v3", "AMS1117-3.3V LDO Regulator", "ic",
            [_port("gnd", "1: GND"), _port("vout", "2: OUT"), _port("vin", "3: IN")],
            [_parameter("vout_target", "V", "Regulated output voltage", {"minimum_exclusive": 0}, 3.3, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "regulator"},
            "Low-dropout 3.3V 1A positive voltage regulator.",
        ),
        _model(
            "ic.74hc00", "74HC00 Quad 2-Input NAND Gate (DIP-14)", "ic",
            [
                _port("a1", "1: 1A"), _port("b1", "2: 1B"), _port("y1", "3: 1Y"),
                _port("a2", "4: 2A"), _port("b2", "5: 2B"), _port("y2", "6: 2Y"), _port("gnd", "7: GND"),
                _port("y3", "8: 3Y"), _port("a3", "9: 3A"), _port("b3", "10: 3B"),
                _port("y4", "11: 4Y"), _port("a4", "12: 4A"), _port("b4", "13: 4B"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_nand"},
            "Quadruple 2-input positive-NAND logic gate IC.",
        ),
        _model(
            "ic.74hc02", "74HC02 Quad 2-Input NOR Gate (DIP-14)", "ic",
            [
                _port("y1", "1: 1Y"), _port("a1", "2: 1A"), _port("b1", "3: 1B"),
                _port("y2", "4: 2Y"), _port("a2", "5: 2A"), _port("b2", "6: 2B"), _port("gnd", "7: GND"),
                _port("a3", "8: 3A"), _port("b3", "9: 3B"), _port("y3", "10: 3Y"),
                _port("a4", "11: 4A"), _port("b4", "12: 4B"), _port("y4", "13: 4Y"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_nor"},
            "Quadruple 2-input positive-NOR logic gate IC.",
        ),
        _model(
            "ic.74hc04", "74HC04 Hex Inverter / NOT Gate (DIP-14)", "ic",
            [
                _port("a1", "1: 1A"), _port("y1", "2: 1Y"), _port("a2", "3: 2A"), _port("y2", "4: 2Y"),
                _port("a3", "5: 3A"), _port("y3", "6: 3Y"), _port("gnd", "7: GND"),
                _port("y4", "8: 4Y"), _port("a4", "9: 4A"), _port("y5", "10: 5Y"), _port("a5", "11: 5A"),
                _port("y6", "12: 6Y"), _port("a6", "13: 6A"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_not"},
            "Six independent CMOS logic inverter gates.",
        ),
        _model(
            "ic.74hc08", "74HC08 Quad 2-Input AND Gate (DIP-14)", "ic",
            [
                _port("a1", "1: 1A"), _port("b1", "2: 1B"), _port("y1", "3: 1Y"),
                _port("a2", "4: 2A"), _port("b2", "5: 2B"), _port("y2", "6: 2Y"), _port("gnd", "7: GND"),
                _port("y3", "8: 3Y"), _port("a3", "9: 3A"), _port("b3", "10: 3B"),
                _port("y4", "11: 4Y"), _port("a4", "12: 4A"), _port("b4", "13: 4B"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_and"},
            "Quadruple 2-input positive-AND logic gate IC.",
        ),
        _model(
            "ic.74hc32", "74HC32 Quad 2-Input OR Gate (DIP-14)", "ic",
            [
                _port("a1", "1: 1A"), _port("b1", "2: 1B"), _port("y1", "3: 1Y"),
                _port("a2", "4: 2A"), _port("b2", "5: 2B"), _port("y2", "6: 2Y"), _port("gnd", "7: GND"),
                _port("y3", "8: 3Y"), _port("a3", "9: 3A"), _port("b3", "10: 3B"),
                _port("y4", "11: 4Y"), _port("a4", "12: 4A"), _port("b4", "13: 4B"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_or"},
            "Quadruple 2-input positive-OR logic gate IC.",
        ),
        _model(
            "ic.74hc86", "74HC86 Quad 2-Input XOR Gate (DIP-14)", "ic",
            [
                _port("a1", "1: 1A"), _port("b1", "2: 1B"), _port("y1", "3: 1Y"),
                _port("a2", "4: 2A"), _port("b2", "5: 2B"), _port("y2", "6: 2Y"), _port("gnd", "7: GND"),
                _port("y3", "8: 3Y"), _port("a3", "9: 3A"), _port("b3", "10: 3B"),
                _port("y4", "11: 4Y"), _port("a4", "12: 4A"), _port("b4", "13: 4B"), _port("vcc", "14: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "logic_xor"},
            "Quadruple 2-input exclusive-OR (XOR) logic gate IC.",
        ),
        _model(
            "ic.74hc595", "74HC595 8-Bit Shift Register (DIP-16)", "ic",
            [
                _port("qb", "1: QB"), _port("qc", "2: QC"), _port("qd", "3: QD"), _port("qe", "4: QE"),
                _port("qf", "5: QF"), _port("qg", "6: QG"), _port("qh", "7: QH"), _port("gnd", "8: GND"),
                _port("qh_prime", "9: QH'"), _port("srclr", "10: SRCLR"), _port("srclk", "11: SRCLK"),
                _port("rclk", "12: RCLK"), _port("oe", "13: OE"), _port("ser", "14: SER"),
                _port("qa", "15: QA"), _port("vcc", "16: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "shift_register"},
            "8-bit serial-in, serial/parallel-out shift register with output latches.",
        ),
        _model(
            "ic.cd4017", "CD4017 Decade Counter / Divider (DIP-16)", "ic",
            [
                _port("q5", "1: Q5"), _port("q1", "2: Q1"), _port("q0", "3: Q0"), _port("q2", "4: Q2"),
                _port("q6", "5: Q6"), _port("q7", "6: Q7"), _port("q3", "7: Q3"), _port("gnd", "8: GND"),
                _port("q8", "9: Q8"), _port("q4", "10: Q4"), _port("q9", "11: Q9"), _port("co", "12: CARRY"),
                _port("en", "13: CLK_EN"), _port("clk", "14: CLK"), _port("rst", "15: RESET"), _port("vcc", "16: VDD"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "counter"},
            "5-stage Johnson decade counter with 10 decoded outputs.",
        ),
        _model(
            "ic.74hc138", "74HC138 3-to-8 Line Decoder (DIP-16)", "ic",
            [
                _port("a", "1: A0"), _port("b", "2: A1"), _port("c", "3: A2"), _port("g2a", "4: E1"),
                _port("g2b", "5: E2"), _port("g1", "6: E3"), _port("y7", "7: Y7"), _port("gnd", "8: GND"),
                _port("y6", "9: Y6"), _port("y5", "10: Y5"), _port("y4", "11: Y4"), _port("y3", "12: Y3"),
                _port("y2", "13: Y2"), _port("y1", "14: Y1"), _port("y0", "15: Y0"), _port("vcc", "16: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "decoder"},
            "High-speed CMOS 3-to-8 line address decoder / demultiplexer.",
        ),
        _model(
            "ic.74ls47", "74LS47 BCD to 7-Segment Decoder (DIP-16)", "ic",
            [
                _port("b", "1: B"), _port("c", "2: C"), _port("lt", "3: LT"), _port("bi_rbo", "4: BI/RBO"),
                _port("rbi", "5: RBI"), _port("d", "6: D"), _port("a", "7: A"), _port("gnd", "8: GND"),
                _port("e", "9: e"), _port("d_seg", "10: d"), _port("c_seg", "11: c"), _port("b_seg", "12: b"),
                _port("a_seg", "13: a"), _port("g_seg", "14: g"), _port("f_seg", "15: f"), _port("vcc", "16: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "decoder"},
            "BCD-to-7-segment display decoder/driver IC.",
        ),
        _model(
            "ic.cd4051", "CD4051 8-Ch Analog Multiplexer (DIP-16)", "ic",
            [
                _port("ch4", "1: CH4"), _port("ch6", "2: CH6"), _port("com", "3: COM"), _port("ch7", "4: CH7"),
                _port("ch5", "5: CH5"), _port("inh", "6: INH"), _port("vee", "7: VEE"), _port("gnd", "8: VSS"),
                _port("c", "9: C"), _port("b", "10: B"), _port("a", "11: A"), _port("ch3", "12: CH3"),
                _port("ch0", "13: CH0"), _port("ch1", "14: CH1"), _port("ch2", "15: CH2"), _port("vcc", "16: VDD"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "mux"},
            "Single 8-channel bidirectional analog multiplexer/demultiplexer.",
        ),
        _model(
            "ic.l293d", "L293D Dual H-Bridge Motor Driver (DIP-16)", "ic",
            [
                _port("en1", "1: EN1"), _port("in1", "2: IN1"), _port("out1", "3: OUT1"), _port("gnd1", "4: GND"),
                _port("gnd2", "5: GND"), _port("out2", "6: OUT2"), _port("in2", "7: IN2"), _port("vcc2", "8: VS_MTR"),
                _port("en2", "9: EN2"), _port("in3", "10: IN3"), _port("out3", "11: OUT3"), _port("gnd3", "12: GND"),
                _port("gnd4", "13: GND"), _port("out4", "14: OUT4"), _port("in4", "15: IN4"), _port("vcc1", "16: VCC_LOG"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "motor_driver"},
            "Quadruple high-current half-H bidirectional DC/stepper motor driver.",
        ),
        _model(
            "ic.uln2003", "ULN2003 7-Ch Darlington Array (DIP-16)", "ic",
            [
                _port("in1", "1: IN1"), _port("in2", "2: IN2"), _port("in3", "3: IN3"), _port("in4", "4: IN4"),
                _port("in5", "5: IN5"), _port("in6", "6: IN6"), _port("in7", "7: IN7"), _port("gnd", "8: GND"),
                _port("com", "9: COM"), _port("out7", "10: OUT7"), _port("out6", "11: OUT6"), _port("out5", "12: OUT5"),
                _port("out4", "13: OUT4"), _port("out3", "14: OUT3"), _port("out2", "15: OUT2"), _port("out1", "16: OUT1"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "driver_array"},
            "High-voltage high-current 7-channel Darlington sink driver array.",
        ),
        _model(
            "ic.a4988", "A4988 Stepper Motor Driver Carrier", "ic",
            [
                _port("en", "1: EN"), _port("ms1", "2: MS1"), _port("ms2", "3: MS2"), _port("ms3", "4: MS3"),
                _port("rst", "5: RST"), _port("slp", "6: SLP"), _port("step", "7: STEP"), _port("dir", "8: DIR"),
                _port("gnd_log", "9: GND"), _port("vdd", "10: VDD"), _port("1b", "11: 1B"), _port("1a", "12: 1A"),
                _port("2a", "13: 2A"), _port("2b", "14: 2B"), _port("gnd_mot", "15: GND_M"), _port("vmot", "16: VMOT"),
            ],
            [_parameter("microstep", "1", "Microstepping divisor", {"minimum_exclusive": 0}, 16.0, required=False)],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "stepper_driver"},
            "Microstepping bipolar stepper motor driver with translator.",
        ),
        _model(
            "ic.mcp3008", "MCP3008 8-Ch 10-Bit SPI ADC (DIP-16)", "ic",
            [
                _port("ch0", "1: CH0"), _port("ch1", "2: CH1"), _port("ch2", "3: CH2"), _port("ch3", "4: CH3"),
                _port("ch4", "5: CH4"), _port("ch5", "6: CH5"), _port("ch6", "7: CH6"), _port("ch7", "8: CH7"),
                _port("dgnd", "9: DGND"), _port("cs", "10: CS/SHDN"), _port("din", "11: DIN"), _port("dout", "12: DOUT"),
                _port("clk", "13: CLK"), _port("agnd", "14: AGND"), _port("vref", "15: VREF"), _port("vdd", "16: VDD"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "adc"},
            "8-channel 10-bit analog-to-digital converter with SPI interface.",
        ),
        _model(
            "ic.pcf8574", "PCF8574 I2C 8-Bit I/O Expander (DIP-16)", "ic",
            [
                _port("a0", "1: A0"), _port("a1", "2: A1"), _port("a2", "3: A2"), _port("p0", "4: P0"),
                _port("p1", "5: P1"), _port("p2", "6: P2"), _port("p3", "7: P3"), _port("gnd", "8: VSS"),
                _port("p4", "9: P4"), _port("p5", "10: P5"), _port("p6", "11: P6"), _port("p7", "12: P7"),
                _port("int_pin", "13: INT"), _port("scl", "14: SCL"), _port("sda", "15: SDA"), _port("vcc", "16: VDD"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "io_expander"},
            "Remote 8-bit quasi-bidirectional I/O expander for I2C-bus.",
        ),
        _model(
            "ic.ds1307", "DS1307 I2C Real-Time Clock (DIP-8)", "ic",
            [
                _port("x1", "1: X1"), _port("x2", "2: X2"), _port("vbat", "3: VBAT"), _port("gnd", "4: GND"),
                _port("sda", "5: SDA"), _port("scl", "6: SCL"), _port("sqw", "7: SQW/OUT"), _port("vcc", "8: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "rtc"},
            "64x8 serial I2C real-time clock/calendar IC.",
        ),
        _model(
            "ic.at24c256", "AT24C256 256Kb I2C EEPROM (DIP-8)", "ic",
            [
                _port("a0", "1: A0"), _port("a1", "2: A1"), _port("a2", "3: A2"), _port("gnd", "4: GND"),
                _port("sda", "5: SDA"), _port("scl", "6: SCL"), _port("wp", "7: WP"), _port("vcc", "8: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "memory"},
            "256-kilobit (32KB) two-wire serial I2C EEPROM non-volatile memory.",
        ),
        _model(
            "ic.max232", "MAX232 RS-232 Transceiver (DIP-16)", "ic",
            [
                _port("c1_pos", "1: C1+"), _port("v_pos", "2: V+"), _port("c1_neg", "3: C1-"), _port("c2_pos", "4: C2+"),
                _port("c2_neg", "5: C2-"), _port("v_neg", "6: V-"), _port("t2out", "7: T2OUT"), _port("r2in", "8: R2IN"),
                _port("r2out", "9: R2OUT"), _port("t2in", "10: T2IN"), _port("t1in", "11: T1IN"), _port("r1out", "12: R1OUT"),
                _port("r1in", "13: R1IN"), _port("t1out", "14: T1OUT"), _port("gnd", "15: GND"), _port("vcc", "16: VCC"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "digital", "behavioral_ic": True, "ic_family": "transceiver"},
            "Dual EIA-232 driver/receiver with integrated charge-pump capacitors.",
        ),
        _model(
            "ic.4n35", "4N35 Phototransistor Optocoupler (DIP-6)", "ic",
            [
                _port("anode", "1: ANODE"), _port("cathode", "2: CATHODE"), _port("nc", "3: NC"),
                _port("emitter", "4: EMITTER"), _port("collector", "5: COLLECTOR"), _port("base", "6: BASE"),
            ],
            [],
            ["dc_operating_point", "transient"],
            {"domain": "analog", "behavioral_ic": True, "ic_family": "optocoupler"},
            "Galvanically isolated infrared LED + phototransistor optocoupler.",
        ),
    ]
    for model in ic_chip_models:
        registry.upsert(model)

    # Extended modules, displays, sensors, drivers & sources.
    twenty_new_models = [
        _model(
            "display.oled_ssd1306", "OLED Display 128x64 (SSD1306)", "display",
            [_port("gnd", "GND"), _port("vcc", "VCC"), _port("scl", "SCL"), _port("sda", "SDA")],
            [
                _parameter("i2c_address", "", "7-bit I2C address (default 60 = 0x3C)", default=60),
                _parameter("brightness", "%", "Display brightness percentage", default=100),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "oled_display"},
            description="128x64 monochrome I2C OLED display module (SSD1306 controller).",
        ),
        _model(
            "display.neopixel_ring_12", "NeoPixel RGB Ring (12-LED)", "display",
            [_port("vcc", "VCC"), _port("gnd", "GND"), _port("din", "DIN"), _port("dout", "DOUT")],
            [
                _parameter("num_leds", "", "Number of addressable WS2812 LEDs", default=12),
                _parameter("red", "", "Red channel intensity (0-255)", default=0),
                _parameter("green", "", "Green channel intensity (0-255)", default=180),
                _parameter("blue", "", "Blue channel intensity (0-255)", default=255),
                _parameter("brightness", "%", "Overall LED brightness (0-100%)", default=80),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "neopixel_ring"},
            description="12-pixel addressable WS2812B RGB LED ring with data-out pass-through.",
        ),
        _model(
            "display.rgb_led", "Common-Cathode RGB LED", "display",
            [_port("red", "Red Anode"), _port("cathode", "Common Cathode"), _port("green", "Green Anode"), _port("blue", "Blue Anode")],
            [
                _parameter("max_current_ma", "mA", "Nominal per-channel forward current", default=20.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "rgb_led"},
            description="4-pin common-cathode RGB LED with independent R/G/B forward junctions.",
        ),
        _model(
            "sensor.ultrasonic_hcsr04", "Ultrasonic Sensor (HC-SR04)", "sensor",
            [_port("vcc", "VCC"), _port("trig", "TRIG"), _port("echo", "ECHO"), _port("gnd", "GND")],
            [
                _parameter("distance_cm", "cm", "Target object distance (2-400 cm)", default=25.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "ultrasonic"},
            description="HC-SR04 ultrasonic rangefinder outputting ECHO pulse proportional to distance.",
        ),
        _model(
            "sensor.pir_hcsr501", "PIR Motion Sensor (HC-SR501)", "sensor",
            [_port("vcc", "VCC"), _port("out", "OUT"), _port("gnd", "GND")],
            [
                _parameter("motion_detected", "", "Motion trigger state (1 = detected, 0 = idle)", default=1),
                _parameter("output_voltage", "V", "Active HIGH output voltage", default=3.3),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "pir_sensor"},
            description="Pyroelectric infrared motion detector module with 3.3V digital output.",
        ),
        _model(
            "sensor.dht22", "DHT22 Temp & Humidity Sensor", "sensor",
            [_port("vcc", "VCC"), _port("data", "DATA"), _port("nc", "NC"), _port("gnd", "GND")],
            [
                _parameter("temperature_c", "degC", "Ambient temperature in Celsius", default=24.5),
                _parameter("humidity_pct", "%", "Relative humidity percentage", default=55.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "dht22"},
            description="Digital calibrated temperature and relative humidity sensor.",
        ),
        _model(
            "sensor.mpu6050", "MPU6050 6-Axis IMU", "sensor",
            [_port("vcc", "VCC"), _port("gnd", "GND"), _port("scl", "SCL"), _port("sda", "SDA"), _port("int", "INT")],
            [
                _parameter("accel_x_g", "g", "X-axis acceleration in g", default=0.0),
                _parameter("accel_y_g", "g", "Y-axis acceleration in g", default=0.0),
                _parameter("accel_z_g", "g", "Z-axis acceleration in g", default=1.0),
                _parameter("gyro_z_dps", "deg/s", "Z-axis angular velocity", default=0.0),
                _parameter("int_threshold_g", "g", "Motion interrupt threshold", default=1.5),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "imu_sensor"},
            description="6-axis MEMS accelerometer and gyroscope with I2C bus and INT pin.",
        ),
        _model(
            "sensor.soil_moisture", "Capacitive Soil Moisture Sensor", "sensor",
            [_port("vcc", "VCC"), _port("gnd", "GND"), _port("aout", "AOUT"), _port("dout", "DOUT")],
            [
                _parameter("moisture_pct", "%", "Volumetric soil moisture (0-100%)", default=45.0),
                _parameter("threshold_pct", "%", "Dry-soil digital trigger threshold", default=35.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "soil_moisture"},
            description="Capacitive soil moisture probe with analog voltage and dry-alarm digital output.",
        ),
        _model(
            "sensor.gas_mq2", "MQ-2 Smoke & Gas Sensor", "sensor",
            [_port("vcc", "VCC"), _port("gnd", "GND"), _port("dout", "DOUT"), _port("aout", "AOUT")],
            [
                _parameter("gas_ppm", "ppm", "Combustible gas / smoke concentration", default=120.0),
                _parameter("alarm_ppm", "ppm", "Digital comparator alarm threshold", default=400.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "gas_sensor"},
            description="SnO2 chemiresistive gas/smoke sensor module with heater and comparator.",
        ),
        _model(
            "sensor.flex", "Flex Bend Sensor (2.2 in)", "sensor",
            [_port("p1", "Pin 1"), _port("p2", "Pin 2")],
            [
                _parameter("bend_angle_deg", "deg", "Flex bend angle (0-90 deg)", default=0.0),
                _parameter("flat_resistance", "ohm", "Unbent nominal resistance", default=25000.0),
                _parameter("bent_resistance", "ohm", "Resistance at 90-degree bend", default=100000.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "flex_sensor"},
            description="Variable resistive flex sensor whose resistance increases with bend angle.",
        ),
        _model(
            "sensor.force_fsr", "Force-Sensitive Resistor (FSR)", "sensor",
            [_port("p1", "Pin 1"), _port("p2", "Pin 2")],
            [
                _parameter("force_n", "N", "Applied normal force in Newtons (0-20 N)", default=0.0),
                _parameter("no_load_resistance", "ohm", "Open/idle resistance at 0 N", default=1000000.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "fsr_sensor"},
            description="Polymer thick-film force sensor whose resistance drops under pressure.",
        ),
        _model(
            "sensor.ir_receiver", "IR Infrared Receiver (VS1838B)", "sensor",
            [_port("out", "OUT"), _port("gnd", "GND"), _port("vcc", "VCC")],
            [
                _parameter("ir_signal", "", "38kHz carrier burst active (1 = active, 0 = idle)", default=0),
                _parameter("nec_code", "", "Decoded NEC command byte (0-255)", default=162),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "ir_receiver"},
            description="38kHz infrared remote control receiver with active-low demodulated OUT.",
        ),
        _model(
            "switch.rotary_encoder", "KY-040 Rotary Encoder", "switch",
            [_port("clk", "CLK"), _port("dt", "DT"), _port("sw", "SW"), _port("vcc", "VCC"), _port("gnd", "GND")],
            [
                _parameter("step_position", "", "Detent step index (integer)", default=0),
                _parameter("button_pressed", "", "Push-shaft switch state (1 = pressed, 0 = released)", default=0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "rotary_encoder"},
            description="Incremental quadrature rotary encoder with push button and pull-up resistors.",
        ),
        _model(
            "switch.keypad_4x4", "4x4 Matrix Membrane Keypad", "switch",
            [
                _port("r1", "Row 1"), _port("r2", "Row 2"), _port("r3", "Row 3"), _port("r4", "Row 4"),
                _port("c1", "Col 1"), _port("c2", "Col 2"), _port("c3", "Col 3"), _port("c4", "Col 4"),
            ],
            [
                _parameter("active_row", "", "Active key row (1-4, 0 = none)", default=0),
                _parameter("active_col", "", "Active key column (1-4, 0 = none)", default=0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "keypad"},
            description="16-key 4x4 row-column matrix keypad bridging active_row to active_col.",
        ),
        _model(
            "switch.dip_4", "4-Position DIP Switch", "switch",
            [
                _port("a1", "A1"), _port("a2", "A2"), _port("a3", "A3"), _port("a4", "A4"),
                _port("b1", "B1"), _port("b2", "B2"), _port("b3", "B3"), _port("b4", "B4"),
            ],
            [
                _parameter("sw1", "", "Switch 1 state (1 = ON, 0 = OFF)", default=0),
                _parameter("sw2", "", "Switch 2 state (1 = ON, 0 = OFF)", default=0),
                _parameter("sw3", "", "Switch 3 state (1 = ON, 0 = OFF)", default=0),
                _parameter("sw4", "", "Switch 4 state (1 = ON, 0 = OFF)", default=0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "dip_switch"},
            description="4-channel SPST DIP switch bank bridging A1..A4 to B1..B4.",
        ),
        _model(
            "actuator.relay_5v", "5V Single-Channel SPDT Relay", "actuator",
            [
                _port("vcc", "VCC"), _port("gnd", "GND"), _port("in", "IN"),
                _port("com", "COM"), _port("no", "NO"), _port("nc", "NC"),
            ],
            [
                _parameter("coil_voltage", "V", "Nominal coil pull-in voltage", default=5.0),
                _parameter("active_high", "", "Trigger polarity (1 = active-HIGH, 0 = active-LOW)", default=1),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "relay"},
            description="Electromechanical SPDT relay module switching COM between NC and NO.",
        ),
        _model(
            "actuator.solenoid", "Push-Pull Linear Solenoid", "actuator",
            [_port("p1", "Coil +"), _port("p2", "Coil -")],
            [
                _parameter("coil_resistance", "ohm", "Solenoid winding DC resistance", default=12.0),
                _parameter("coil_inductance", "H", "Solenoid winding inductance", default=0.015),
                _parameter("force_constant", "N/A", "Electromagnetic force per Ampere", default=4.5),
                _parameter("max_stroke_mm", "mm", "Maximum plunger travel", default=10.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "solenoid"},
            description="Inductive push-pull linear solenoid actuator with force and stroke telemetry.",
        ),
        _model(
            "driver.l298n_module", "L298N Dual H-Bridge Driver", "driver",
            [
                _port("in1", "IN1"), _port("in2", "IN2"), _port("in3", "IN3"), _port("in4", "IN4"),
                _port("ena", "ENA"), _port("enb", "ENB"),
                _port("out1", "OUT1"), _port("out2", "OUT2"), _port("out3", "OUT3"), _port("out4", "OUT4"),
                _port("vms", "VMS (12V)"), _port("gnd", "GND"), _port("v5", "5V"),
            ],
            [
                _parameter("vdrop", "V", "H-bridge saturation voltage drop", default=1.4),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "hbridge_driver"},
            description="Dual full-bridge high-current motor driver module with onboard 5V regulator.",
        ),
        _model(
            "source.battery_9v", "9V Alkaline Battery", "source",
            [_port("positive", "Positive (+)"), _port("negative", "Negative (-)")],
            [
                _parameter("voltage", "V", "Open-circuit battery voltage", default=9.0),
                _parameter("internal_resistance", "ohm", "Internal series resistance", default=1.5),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "battery"},
            description="9V DC alkaline battery source with internal series resistance.",
        ),
        _model(
            "source.solar_panel", "Mini 6V Solar Panel", "source",
            [_port("positive", "Positive (+)"), _port("negative", "Negative (-)")],
            [
                _parameter("voc", "V", "Open-circuit voltage at 1000 W/m2", default=6.0),
                _parameter("isc", "A", "Short-circuit current at 1000 W/m2", default=0.25),
                _parameter("irradiance_wm2", "W/m2", "Solar irradiance (0-1200 W/m2)", default=800.0),
            ],
            analyses=["dc_operating_point", "transient"],
            capabilities={"domain": "analog", "behavioral_ic": True, "component_family": "solar_panel"},
            description="Photovoltaic solar cell array modeled with photocurrent, dark diode, and Rs.",
        ),
    ]
    for model in twenty_new_models:
        registry.upsert(model)

    # Backward-compatible aliases so legacy & frontend model IDs resolve cleanly.
    registry.register_alias("mcu.esp32_nodemcu", "mcu.esp8266")
    registry.register_alias("mcu.stm32_bluepill", "mcu.stm32")
    registry.register_alias("breadboard.perfboard", "physical.perfboard")
    registry.register_alias("interface.uart", "communication.uart")
    registry.register_alias("ic.opamp", "semiconductor.opamp_ideal")

    # Auto-load modular component packages from src/mgixlab/components/
    from mgixlab.components import discover_component_bundles

    seen_bundles: set[int] = set()
    for bundle in discover_component_bundles().values():
        if id(bundle) in seen_bundles:
            continue
        seen_bundles.add(id(bundle))
        ports = []
        for p in bundle.ports:
            ports.append(
                PortDefinition(
                    id=p.id,
                    name=p.name,
                    domain=p.domain,
                    interface=p.interface,
                    direction=p.direction,
                    properties=dict(p.properties),
                )
            )
            for alias_pid in p.aliases:
                ports.append(
                    PortDefinition(
                        id=alias_pid,
                        name=f"{p.name} ({alias_pid})",
                        domain=p.domain,
                        interface=p.interface,
                        direction=p.direction,
                        properties={**p.properties, "alias_of": p.id},
                    )
                )

        params = [
            ParameterDefinition(
                id=prm["id"],
                name=prm.get("name"),
                data_type=prm.get("data_type", "number"),
                default=prm.get("default"),
                required=prm.get("required", False),
                unit=prm.get("unit"),
                description=prm.get("description", ""),
                constraints=prm.get("constraints", {}),
            )
            for prm in bundle.parameters
        ]

        caps = dict(bundle.capabilities)
        if "spice_element" in caps and "spice_terminals" not in caps:
            caps["spice_terminals"] = [p.id for p in bundle.ports]

        registry.upsert(
            ComponentModelDefinition(
                id=bundle.model_id,
                name=bundle.name,
                category=bundle.category,
                description=bundle.description or f"{bundle.name} modular component model.",
                ports=ports,
                parameters=params,
                supported_analyses=list(bundle.supported_analyses),
                capabilities=caps,
            )
        )
        registry._aliases.pop(bundle.model_id, None)
        for alias_id in bundle.aliases:
            if alias_id != bundle.model_id:
                registry.register_alias(alias_id, bundle.model_id)

    _BUILTIN_REGISTRY_CACHE = registry
    return registry
