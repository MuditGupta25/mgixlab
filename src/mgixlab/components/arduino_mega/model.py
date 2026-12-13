from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.arduino_mega.behavior import eval_arduino_mega

_DIG = (
    [PortSpec(f"d{i}", f"D{i}", interface="digital", direction="bidirectional") for i in range(54)]
    + [
        PortSpec("sda", "SDA (D20)", interface="digital", direction="bidirectional"),
        PortSpec("scl", "SCL (D21)", interface="digital", direction="bidirectional"),
    ]
)
_ANA = [PortSpec(f"a{i}", f"A{i}", interface="analog", direction="input") for i in range(16)]

BUNDLE = ComponentBundle(
    model_id="mcu.arduino_mega",
    name="Arduino Mega 2560 (ATmega2560)",
    category="microcontroller",
    ports=[
        PortSpec("5v", "5V", interface="power"),
        PortSpec("5v_r1", "5V Header Right 1", interface="power"),
        PortSpec("5v_r2", "5V Header Right 2", interface="power"),
        PortSpec("3v3", "3.3V", interface="power", direction="output"),
        PortSpec("vin", "VIN", interface="power", direction="input"),
        PortSpec("ioref", "IOREF", interface="power", direction="output"),
        PortSpec("gnd", "GND", interface="ground"),
        PortSpec("gnd1", "GND1", interface="ground"),
        PortSpec("gnd2", "GND2", interface="ground"),
        PortSpec("gnd_r1", "GND Header Right 1", interface="ground"),
        PortSpec("gnd_r2", "GND Header Right 2", interface="ground"),
        PortSpec("reset", "RESET (Active Low)", interface="digital", direction="input"),
        PortSpec("aref", "AREF", interface="analog", direction="input"),
        PortSpec("nc", "NC (Not Connected)", interface="nc"),
        *_DIG,
        *_ANA,
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 5.0},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "5v", "gnd_port": "gnd", "clock_mhz": 16},
    mcu_handler=eval_arduino_mega,
)
