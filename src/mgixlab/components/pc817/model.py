from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.pc817.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="ic.pc817",
    name="PC817 Optocoupler",
    category="ic",
    ports=[
        PortSpec("anode", "A"),
        PortSpec("cathode", "K"),
        PortSpec("emitter", "E"),
        PortSpec("collector", "C"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
