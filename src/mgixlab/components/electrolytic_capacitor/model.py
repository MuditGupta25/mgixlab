from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.electrolytic_capacitor.behavior import stamp_electrolytic_capacitor

BUNDLE = ComponentBundle(
    model_id="passive.electrolytic_capacitor",
    name="Electrolytic Capacitor",
    category="passive",
    aliases=["passive.capacitor_electrolytic"],
    ports=[
        PortSpec("positive", "Positive (+)", aliases=["a", "1"]),
        PortSpec("negative", "Negative (-)", aliases=["b", "2"]),
    ],
    parameters=[
        {"id": "capacitance", "data_type": "number", "default": 10e-6, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "esr", "data_type": "number", "default": 0.05, "constraints": {"minimum": 0.0}},
    ],
    capabilities={"spice_element": "C", "polarized": True},
    spice_handler=stamp_electrolytic_capacitor,
)
