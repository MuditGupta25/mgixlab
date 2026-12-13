from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.bridge_rectifier.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="semiconductor.bridge_rectifier",
    name="Bridge Rectifier (DB107)",
    category="semiconductor",
    ports=[
        PortSpec("plus", "+"),
        PortSpec("ac1", "AC1"),
        PortSpec("ac2", "AC2"),
        PortSpec("minus", "-"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
