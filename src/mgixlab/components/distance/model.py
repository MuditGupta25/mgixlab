from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.distance.behavior import eval_distance_sensor

BUNDLE = ComponentBundle(
    model_id="sensor.distance",
    name="Ultrasonic Distance Sensor (HC-SR04)",
    category="sensor",
    aliases=["sensor.hc_sr04"],
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input", aliases=["supply"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input", aliases=["ground"]),
        PortSpec("trig", "Trigger Input", interface="digital", direction="input"),
        PortSpec("echo", "Echo Pulse Output", interface="digital", direction="output"),
        PortSpec("out", "Analog Distance Output", interface="analog", direction="output", aliases=["output"]),
    ],
    parameters=[
        {"id": "distance_cm", "data_type": "number", "default": 50.0, "constraints": {"minimum": 2.0, "maximum": 400.0}},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_distance_sensor,
)
