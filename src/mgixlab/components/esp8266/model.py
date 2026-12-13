from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.esp8266.behavior import eval_esp8266

_GPIOS = [0, 1, 2, 3, 4, 5, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35]
_DIG = [PortSpec(f"gpio{i}", f"GPIO{i}", interface="digital", direction="bidirectional") for i in _GPIOS] + [
    PortSpec("rx0", "RX0 (GPIO3)", interface="digital", direction="bidirectional", aliases=["rx"]),
    PortSpec("tx0", "TX0 (GPIO1)", interface="digital", direction="bidirectional", aliases=["tx"]),
    PortSpec("clk", "SCLK", interface="digital", direction="bidirectional"),
    PortSpec("sd0", "SD0 / MISO", interface="digital", direction="bidirectional"),
    PortSpec("sd1", "SD1 / MOSI", interface="digital", direction="bidirectional"),
    PortSpec("sd2", "SD2", interface="digital", direction="bidirectional"),
    PortSpec("sd3", "SD3", interface="digital", direction="bidirectional"),
    PortSpec("cmd", "CMD / CS", interface="digital", direction="bidirectional"),
]

BUNDLE = ComponentBundle(
    model_id="mcu.esp8266",
    name="ESP8266 / NodeMCU DevKit",
    category="microcontroller",
    ports=[
        PortSpec("3v3", "3.3V", interface="power"),
        PortSpec("5v", "VIN / 5V", interface="power", direction="input", aliases=["vin"]),
        PortSpec("gnd", "GND", interface="ground"),
        PortSpec("gnd2", "GND2", interface="ground"),
        PortSpec("gnd3", "GND3", interface="ground"),
        PortSpec("en", "EN (CH_PD)", interface="digital", direction="input"),
        PortSpec("rst", "RST", interface="digital", direction="input"),
        *_DIG,
        PortSpec("a0", "A0 (ADC0)", interface="analog", direction="input"),
        PortSpec("vp", "VP (GPIO36)", interface="analog", direction="input"),
        PortSpec("vn", "VN (GPIO39)", interface="analog", direction="input"),
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 3.3},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "3v3", "gnd_port": "gnd", "clock_mhz": 80, "wifi": True},
    mcu_handler=eval_esp8266,
)
