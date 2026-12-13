from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.temperature.behavior import eval_temp_sensor

BUNDLE = ComponentBundle(
    model_id="sensor.temperature",
    name="Analog Temperature Sensor (TMP36 / LM35)",
    category="sensor",
    aliases=["sensor.tmp36"],
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input", aliases=["supply"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input", aliases=["ground"]),
        PortSpec("out", "Analog Output", interface="analog", direction="output", aliases=["output"]),
    ],
    parameters=[{"id": "temperature_c", "data_type": "number", "default": 25.0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_temp_sensor,
)
