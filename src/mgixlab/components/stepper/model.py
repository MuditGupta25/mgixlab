from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.stepper.behavior import stamp_stepper

BUNDLE = ComponentBundle(
    model_id="actuator.stepper",
    name="Bipolar Stepper Motor (NEMA 17)",
    category="actuator",
    aliases=["actuator.stepper"],
    ports=[
        PortSpec("a1", "Coil A+"),
        PortSpec("a2", "Coil A-"),
        PortSpec("b1", "Coil B+"),
        PortSpec("b2", "Coil B-"),
    ],
    parameters=[
        {"id": "coil_resistance", "data_type": "number", "default": 4.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "coil_inductance", "data_type": "number", "default": 3e-3, "constraints": {"minimum_exclusive": 0.0}},
    ],
    capabilities={"spice_element": "STEPPER"},
    spice_handler=stamp_stepper,
)
