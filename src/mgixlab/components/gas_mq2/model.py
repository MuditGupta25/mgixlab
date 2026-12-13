from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.gas_mq2.behavior import eval_gas_mq2

BUNDLE = ComponentBundle(
    model_id="sensor.gas_mq2",
    name="MQ-2 Gas & Smoke Sensor",
    category="sensor",
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("ao", "Analog Output", interface="analog", direction="output", aliases=["aout"]),
        PortSpec("do", "Digital Threshold Output", interface="digital", direction="output", aliases=["dout"]),
    ],
    parameters=[
        {"id": "ppm", "data_type": "number", "default": 100.0, "constraints": {"minimum": 0.0}},
        {"id": "threshold_ppm", "data_type": "number", "default": 300.0},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_gas_mq2,
)
