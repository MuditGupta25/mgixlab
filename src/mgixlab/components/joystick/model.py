from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.joystick.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.joystick",
    name="2-Axis Analog Joystick",
    category="sensor",
    ports=[
        PortSpec("gnd", "GND"),
        PortSpec("vcc", "+5V"),
        PortSpec("vrx", "VRx"),
        PortSpec("vry", "VRy"),
        PortSpec("sw", "SW"),
    ],
    parameters=[{'id': 'x', 'data_type': 'number', 'default': 0.5}, {'id': 'y', 'data_type': 'number', 'default': 0.5}, {'id': 'pressed', 'data_type': 'number', 'default': 0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
