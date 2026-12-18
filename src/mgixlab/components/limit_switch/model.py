from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.limit_switch.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="switch.limit",
    name="Limit Micro Switch",
    category="switch",
    ports=[
        PortSpec("com", "COM", aliases=["c", "common"]),
        PortSpec("no", "NO"),
        PortSpec("nc", "NC"),
    ],
    parameters=[{"id": "pressed", "data_type": "number", "default": 0}],
    capabilities={"behavioral_ic": True, "component_family": "limit_switch"},
    behavioral_handler=eval_component,
    description="SPDT lever micro limit switch with COM, NO, and NC contacts.",
)
