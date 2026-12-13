from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.adc.behavior import eval_adc

BUNDLE = ComponentBundle(
    model_id="ic.adc",
    name="Multi-Channel ADC (ADS1115 / Generic)",
    category="ic",
    aliases=["interface.adc"],
    ports=[
        PortSpec("vdd", "Supply VDD", interface="power", direction="input", aliases=["vcc"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("clk", "Clock / SCL", interface="digital", direction="input", aliases=["scl"]),
        PortSpec("dout", "Data Out / SDA", interface="digital", direction="bidirectional", aliases=["sda"]),
        PortSpec("addr", "I2C Address Select", interface="digital", direction="input"),
        PortSpec("alrt", "Alert / Ready", interface="digital", direction="output"),
        PortSpec("vin", "Analog Input A0", interface="analog", direction="input", aliases=["analog_in"]),
        PortSpec("a1", "Analog Input A1", interface="analog", direction="input"),
        PortSpec("a2", "Analog Input A2", interface="analog", direction="input"),
        PortSpec("a3", "Analog Input A3", interface="analog", direction="input"),
        PortSpec("digital_out", "Digital Bus Out", interface="digital", direction="output"),
    ],
    parameters=[
        {"id": "bits", "data_type": "number", "default": 12},
        {"id": "vref", "data_type": "number", "default": 5.0},
        {"id": "threshold", "data_type": "number", "default": 2.5},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_adc,
)
