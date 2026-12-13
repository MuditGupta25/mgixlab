from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.tip120.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="semiconductor.tip120",
    name="TIP120 NPN Darlington",
    category="semiconductor",
    ports=[
        PortSpec("base", "B"),
        PortSpec("collector", "C"),
        PortSpec("emitter", "E"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
