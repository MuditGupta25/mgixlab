from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.robot_wheel.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="robotics.wheel",
    name="Robot Drive Wheel (65mm)",
    category="actuator",
    ports=[
        PortSpec("hub", "HUB", domain="mechanical", aliases=["axle", "shaft"]),
    ],
    parameters=[
        {"id": "diameter_mm", "data_type": "number", "default": 65.0},
        {"id": "speed_rpm", "data_type": "number", "default": 0.0},
        {"id": "direction", "data_type": "number", "default": 1},
    ],
    capabilities={"behavioral_ic": True, "component_family": "wheel"},
    behavioral_handler=eval_component,
    description="65mm robot drive wheel with mechanical hub coupling.",
)
