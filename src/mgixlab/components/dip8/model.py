from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.dip8.behavior import eval_dip8

BUNDLE = ComponentBundle(
    model_id="ic.dip8",
    name="Generic 8-Pin DIP IC",
    category="ic",
    ports=[PortSpec(f"p{i}", f"Pin {i}") for i in range(1, 9)],
    parameters=[{"id": "pin_resistance", "data_type": "number", "default": 1e9}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_dip8,
)
