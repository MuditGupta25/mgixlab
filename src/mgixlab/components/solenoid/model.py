from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.solenoid.behavior import stamp_solenoid

BUNDLE = ComponentBundle(
    model_id="actuator.solenoid",
    name="Electromechanical Solenoid",
    category="actuator",
    ports=[
        PortSpec("positive", "Coil Positive (+)", aliases=["p1"]),
        PortSpec("negative", "Coil Negative (-)", aliases=["p2"]),
    ],
    parameters=[
        {"id": "resistance", "data_type": "number", "default": 12.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "inductance", "data_type": "number", "default": 15e-3, "constraints": {"minimum_exclusive": 0.0}},
    ],
    capabilities={"spice_element": "RL"},
    spice_handler=stamp_solenoid,
)
