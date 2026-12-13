from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.soil_moisture.behavior import eval_soil_moisture

BUNDLE = ComponentBundle(
    model_id="sensor.soil_moisture",
    name="Soil Moisture Sensor Module",
    category="sensor",
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("out", "Analog Output", interface="analog", direction="output", aliases=["aout"]),
        PortSpec("do", "Digital Output", interface="digital", direction="output", aliases=["dout"]),
    ],
    parameters=[
        {"id": "moisture", "data_type": "number", "default": 0.4, "constraints": {"minimum": 0.0, "maximum": 1.0}},
        {"id": "threshold", "data_type": "number", "default": 0.5},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_soil_moisture,
)
