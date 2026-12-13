from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.photoresistor.behavior import stamp_photoresistor

BUNDLE = ComponentBundle(
    model_id="sensor.photoresistor",
    name="Photoresistor (LDR)",
    category="sensor",
    aliases=["sensor.ldr"],
    ports=[
        PortSpec("1", "Terminal 1", aliases=["a"]),
        PortSpec("2", "Terminal 2", aliases=["b"]),
    ],
    parameters=[
        {"id": "lux", "data_type": "number", "default": 500.0, "constraints": {"minimum": 0.0}},
        {"id": "r_dark", "data_type": "number", "default": 1e6, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "r_10lux", "data_type": "number", "default": 10000.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "gamma", "data_type": "number", "default": 0.7, "constraints": {"minimum_exclusive": 0.0}},
    ],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_photoresistor,
)
