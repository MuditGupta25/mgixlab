from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.bldc_motor.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="actuator.bldc_motor",
    name="BLDC Brushless Motor",
    category="actuator",
    ports=[
        PortSpec("u", "U", aliases=["a", "phase_a"]),
        PortSpec("v", "V", aliases=["b", "phase_b"]),
        PortSpec("w", "W", aliases=["c", "phase_c"]),
    ],
    parameters=[
        {"id": "kv", "data_type": "number", "default": 1000.0},
        {"id": "phase_resistance", "data_type": "number", "default": 1.0},
        {"id": "preview_rpm", "data_type": "number", "default": 0.0},
    ],
    capabilities={"behavioral_ic": True, "component_family": "bldc_motor"},
    behavioral_handler=eval_component,
    description="3-phase star-connected brushless DC outrunner motor.",
)
