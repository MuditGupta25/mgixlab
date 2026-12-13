from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.esp32_s3.behavior import eval_esp32_s3

_GPIOS = [
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
    15, 16, 17, 18, 19, 20, 21, 35, 36, 37, 38, 39, 40, 41, 42, 45, 46, 47, 48,
]
_DIG = [PortSpec(f"gpio{i}", f"GPIO{i}", interface="digital", direction="bidirectional") for i in _GPIOS] + [
    PortSpec("rx0", "RX0 (GPIO44)", interface="digital", direction="bidirectional"),
    PortSpec("tx0", "TX0 (GPIO43)", interface="digital", direction="bidirectional"),
]

BUNDLE = ComponentBundle(
    model_id="mcu.esp32_s3",
    name="ESP32-S3 DevKit",
    category="microcontroller",
    ports=[
        PortSpec("3v3", "3V3", interface="power"),
        PortSpec("3v3_2", "3V3_2", interface="power"),
        PortSpec("5v", "5V", interface="power", direction="input"),
        PortSpec("gnd", "GND", interface="ground"),
        PortSpec("gnd2", "GND2", interface="ground"),
        PortSpec("gnd3", "GND3", interface="ground"),
        PortSpec("gnd4", "GND4", interface="ground"),
        PortSpec("rst", "RST", interface="digital", direction="input"),
        *_DIG,
        PortSpec("a0", "ADC1_0 (GPIO1)", interface="analog", direction="input"),
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 3.3},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "3v3", "gnd_port": "gnd", "clock_mhz": 240, "wifi": True, "ble": True},
    mcu_handler=eval_esp32_s3,
)
