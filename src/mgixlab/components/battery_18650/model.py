from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.battery_18650.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="source.battery_18650",
    name="18650 Li-Ion Cell (3.7V)",
    category="source",
    ports=[
        PortSpec("negative", "Negative (-)", aliases=["neg"]),
        PortSpec("positive", "Positive (+)", aliases=["pos"]),
    ],
    parameters=[
        {"id": "voltage", "data_type": "number", "default": 3.7},
        {"id": "internal_resistance", "data_type": "number", "default": 0.05},
        {"id": "capacity_mah", "data_type": "number", "default": 2600.0},
    ],
    capabilities={"behavioral_ic": True, "component_family": "battery"},
    behavioral_handler=eval_component,
    description="3.7V nominal 18650 lithium-ion cell with internal ESR.",
)
