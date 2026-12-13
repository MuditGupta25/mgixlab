from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.hall_a3144.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.hall_a3144",
    name="A3144 Hall-Effect Sensor",
    category="sensor",
    ports=[
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
        PortSpec("out", "OUT"),
    ],
    parameters=[{'id': 'magnet', 'data_type': 'number', 'default': 0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
