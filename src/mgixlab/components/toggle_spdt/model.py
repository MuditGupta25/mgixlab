from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.toggle_spdt.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="switch.toggle_spdt",
    name="SPDT Toggle Switch",
    category="switch",
    ports=[
        PortSpec("a", "A"),
        PortSpec("common", "COM"),
        PortSpec("b", "B"),
    ],
    parameters=[{'id': 'position', 'data_type': 'number', 'default': 0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
