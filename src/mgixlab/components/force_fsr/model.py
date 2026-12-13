from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.force_fsr.behavior import stamp_fsr

BUNDLE = ComponentBundle(
    model_id="sensor.force_fsr",
    name="Force Sensitive Resistor (FSR)",
    category="sensor",
    ports=[
        PortSpec("1", "Pin 1", aliases=["p1"]),
        PortSpec("2", "Pin 2", aliases=["p2"]),
    ],
    parameters=[
        {"id": "force_n", "data_type": "number", "default": 0.0, "constraints": {"minimum": 0.0}},
        {"id": "r_no_load", "data_type": "number", "default": 1e7},
    ],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_fsr,
)
