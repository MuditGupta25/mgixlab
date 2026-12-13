from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.reed_switch.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="switch.reed_switch",
    name="Magnetic Reed Switch",
    category="switch",
    ports=[
        PortSpec("a", "1"),
        PortSpec("b", "2"),
    ],
    parameters=[{'id': 'closed', 'data_type': 'number', 'default': 0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
