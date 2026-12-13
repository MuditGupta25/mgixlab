from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.light.behavior import eval_light_sensor

BUNDLE = ComponentBundle(
    model_id="sensor.light",
    name="Ambient Light Sensor Module",
    category="sensor",
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input", aliases=["supply"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input", aliases=["ground"]),
        PortSpec("out", "Analog Output", interface="analog", direction="output", aliases=["output"]),
    ],
    parameters=[{"id": "lux", "data_type": "number", "default": 500.0, "constraints": {"minimum": 0.0}}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_light_sensor,
)
