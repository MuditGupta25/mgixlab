from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.dc_battery_9v.behavior import stamp_battery_9v

BUNDLE = ComponentBundle(
    model_id="source.dc_battery_9v",
    name="9V DC Battery",
    category="source",
    aliases=["source.battery_9v"],
    ports=[
        PortSpec("positive", "Positive (+)", direction="output"),
        PortSpec("negative", "Negative (-)", direction="output"),
    ],
    parameters=[
        {"id": "voltage", "data_type": "number", "default": 9.0},
        {"id": "internal_resistance", "data_type": "number", "default": 1.5, "constraints": {"minimum": 0.0}},
    ],
    capabilities={"spice_element": "V"},
    spice_handler=stamp_battery_9v,
)
