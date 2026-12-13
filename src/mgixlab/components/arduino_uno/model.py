from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.arduino_uno.behavior import eval_arduino_uno

_PWM = {3, 5, 6, 9, 10, 11}
_DIG = [
    PortSpec(f"d{i}", f"D{i}" + (" (PWM)" if i in _PWM else ""), interface="digital", direction="bidirectional")
    for i in range(14)
] + [
    PortSpec("sda", "SDA (A4)", interface="digital", direction="bidirectional"),
    PortSpec("scl", "SCL (A5)", interface="digital", direction="bidirectional"),
]
_ANA = [PortSpec(f"a{i}", f"A{i}", interface="analog", direction="input") for i in range(6)]

BUNDLE = ComponentBundle(
    model_id="mcu.arduino_uno",
    name="Arduino Uno (ATmega328P)",
    category="microcontroller",
    ports=[
        PortSpec("5v", "5V Regulated Rail", interface="power"),
        PortSpec("3v3", "3.3V Regulated Rail", interface="power", direction="output"),
        PortSpec("vin", "VIN External Supply", interface="power", direction="input"),
        PortSpec("ioref", "IOREF", interface="power", direction="output"),
        PortSpec("gnd", "GND", interface="ground"),
        PortSpec("gnd1", "GND1", interface="ground"),
        PortSpec("gnd2", "GND2", interface="ground"),
        PortSpec("reset", "RESET (Active Low)", interface="digital", direction="input"),
        PortSpec("aref", "AREF Analog Reference", interface="analog", direction="input"),
        PortSpec("nc", "NC (Not Connected)", interface="nc"),
        *_DIG,
        *_ANA,
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 5.0},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "5v", "gnd_port": "gnd", "clock_mhz": 16},
    mcu_handler=eval_arduino_uno,
)
