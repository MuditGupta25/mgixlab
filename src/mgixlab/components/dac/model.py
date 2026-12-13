from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.dac.behavior import eval_dac

BUNDLE = ComponentBundle(
    model_id="ic.dac",
    name="12-Bit I2C DAC (MCP4725)",
    category="ic",
    aliases=["interface.dac"],
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground 1", interface="ground", direction="input"),
        PortSpec("gnd2", "Ground 2", interface="ground", direction="input"),
        PortSpec("scl", "I2C Clock (SCL)", interface="digital", direction="input"),
        PortSpec("sda", "I2C Data (SDA)", interface="digital", direction="bidirectional"),
        PortSpec("a0", "Address Pin A0", interface="digital", direction="input"),
        PortSpec("vout", "Analog Output", interface="analog", direction="output", aliases=["analog_out"]),
        PortSpec("digital_in", "Digital Code Input", interface="digital", direction="input"),
    ],
    parameters=[
        {"id": "code", "data_type": "number", "default": 2048},
        {"id": "bits", "data_type": "number", "default": 12},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_dac,
)
