from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.potentiometer.behavior import stamp_potentiometer

BUNDLE = ComponentBundle(
    model_id="passive.potentiometer",
    name="Potentiometer",
    category="passive",
    ports=[
        PortSpec("1", "Terminal 1 (CCW)", aliases=["a"]),
        PortSpec("2", "Wiper", aliases=["wiper"]),
        PortSpec("3", "Terminal 3 (CW)", aliases=["b"]),
    ],
    parameters=[
        {"id": "resistance", "data_type": "number", "default": 10000.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "position", "data_type": "number", "default": 0.5, "constraints": {"minimum": 0.0, "maximum": 1.0}},
    ],
    capabilities={"spice_element": "R_POT", "ideal_linear": True},
    spice_handler=stamp_potentiometer,
)
