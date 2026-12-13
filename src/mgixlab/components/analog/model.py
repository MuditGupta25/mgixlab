from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.analog.behavior import eval_analog_sensor

BUNDLE = ComponentBundle(
    model_id="sensor.analog",
    name="Generic Analog Sensor",
    category="sensor",
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input", aliases=["supply"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input", aliases=["ground"]),
        PortSpec("out", "Analog Output", interface="analog", direction="output", aliases=["output"]),
    ],
    parameters=[{"id": "value", "data_type": "number", "default": 0.5, "constraints": {"minimum": 0.0, "maximum": 1.0}}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_analog_sensor,
)
