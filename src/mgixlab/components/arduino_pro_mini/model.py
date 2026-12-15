from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.arduino_pro_mini.behavior import eval_mcu

BUNDLE = ComponentBundle(
    model_id="mcu.arduino_pro_mini",
    name="Arduino Pro Mini",
    category="microcontroller",
    ports=[
        PortSpec("vin", "RAW"),
        PortSpec("gnd", "GND", aliases=["gnd2", "ftdi_blk", "ftdi_gnd"]),
        PortSpec("reset", "RST", aliases=["rst2", "ftdi_dtr"]),
        PortSpec("5v", "VCC", aliases=["ftdi_vcc"]),
        PortSpec("a3", "A3"),
        PortSpec("a2", "A2"),
        PortSpec("a1", "A1"),
        PortSpec("a0", "A0"),
        PortSpec("d13", "D13"),
        PortSpec("d12", "D12"),
        PortSpec("d11", "D11"),
        PortSpec("d10", "D10"),
        PortSpec("d1", "TXO", aliases=["ftdi_txo"]),
        PortSpec("d0", "RXI", aliases=["ftdi_rxi"]),
        PortSpec("d2", "D2"),
        PortSpec("d3", "D3"),
        PortSpec("d4", "D4"),
        PortSpec("d5", "D5"),
        PortSpec("d6", "D6"),
        PortSpec("d7", "D7"),
        PortSpec("d8", "D8"),
        PortSpec("d9", "D9"),
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 5.0},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "5v", "gnd_port": "gnd", "clock_mhz": 16},
    mcu_handler=eval_mcu,
)
