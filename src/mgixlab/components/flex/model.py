from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.flex.behavior import stamp_flex

BUNDLE = ComponentBundle(
    model_id="sensor.flex",
    name="Flex Bend Sensor",
    category="sensor",
    ports=[
        PortSpec("1", "Pin 1", aliases=["p1"]),
        PortSpec("2", "Pin 2", aliases=["p2"]),
    ],
    parameters=[
        {"id": "bend_angle", "data_type": "number", "default": 0.0, "constraints": {"minimum": 0.0, "maximum": 180.0}},
        {"id": "r_flat", "data_type": "number", "default": 25000.0},
        {"id": "r_bent", "data_type": "number", "default": 100000.0},
    ],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_flex,
)
