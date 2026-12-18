from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.rocker_switch.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="switch.rocker",
    name="Rocker Switch (SPST)",
    category="switch",
    ports=[
        PortSpec("a", "A", aliases=["1"]),
        PortSpec("b", "B", aliases=["2"]),
    ],
    parameters=[
        {"id": "closed", "data_type": "number", "default": 0},
        {"id": "position", "data_type": "number", "default": 0},
    ],
    capabilities={"behavioral_ic": True, "component_family": "rocker_switch"},
    behavioral_handler=eval_component,
    description="2-pin SPST power rocker switch.",
)
