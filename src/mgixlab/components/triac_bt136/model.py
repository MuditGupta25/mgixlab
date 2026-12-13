from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.triac_bt136.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="semiconductor.triac_bt136",
    name="BT136 TRIAC",
    category="semiconductor",
    ports=[
        PortSpec("mt1", "MT1"),
        PortSpec("mt2", "MT2"),
        PortSpec("gate", "GATE"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
