from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.ammeter.behavior import stamp_ammeter

BUNDLE = ComponentBundle(
    model_id="instrument.ammeter",
    name="Ideal Ammeter",
    category="instrument",
    ports=[
        PortSpec("positive", "Positive (+)", aliases=["a"]),
        PortSpec("negative", "Negative (-)", aliases=["b"]),
    ],
    parameters=[{"id": "shunt_resistance", "data_type": "number", "default": 1e-6, "constraints": {"minimum": 0.0}}],
    capabilities={"spice_element": "V_SENSE"},
    spice_handler=stamp_ammeter,
)
