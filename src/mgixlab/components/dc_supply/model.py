from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.dc_supply.behavior import stamp_dc_supply

BUNDLE = ComponentBundle(
    model_id="source.dc_supply",
    name="DC Power Supply",
    category="source",
    aliases=["source.power_supply"],
    ports=[
        PortSpec("positive", "Positive (+)", direction="output", aliases=["vcc", "a"]),
        PortSpec("negative", "Negative (-)", direction="output", aliases=["gnd", "b"]),
    ],
    parameters=[
        {"id": "voltage", "data_type": "number", "default": 5.0},
        {"id": "internal_resistance", "data_type": "number", "default": 1e-6, "constraints": {"minimum": 0.0}},
    ],
    capabilities={"spice_element": "V"},
    spice_handler=stamp_dc_supply,
)
