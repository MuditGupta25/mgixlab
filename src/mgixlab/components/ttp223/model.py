from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.ttp223.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.ttp223",
    name="TTP223 Capacitive Touch Sensor",
    category="sensor",
    ports=[
        PortSpec("gnd", "GND"),
        PortSpec("out", "I/O", aliases=["io", "sig", "signal", "do"]),
        PortSpec("vcc", "VCC"),
    ],
    parameters=[{"id": "touched", "data_type": "number", "default": 0}],
    capabilities={"behavioral_ic": True, "component_family": "touch_sensor"},
    behavioral_handler=eval_component,
    description="Single-channel capacitive touch sensor breakout (active HIGH output).",
)
