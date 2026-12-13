import math
from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.thermistor.behavior import stamp_thermistor

BUNDLE = ComponentBundle(
    model_id="sensor.thermistor",
    name="NTC Thermistor",
    category="sensor",
    aliases=["sensor.ntc_thermistor"],
    ports=[
        PortSpec("1", "Terminal 1", aliases=["a"]),
        PortSpec("2", "Terminal 2", aliases=["b"]),
    ],
    parameters=[
        {"id": "temperature_c", "data_type": "number", "default": 25.0},
        {"id": "r25", "data_type": "number", "default": 10000.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "beta", "data_type": "number", "default": 3950.0, "constraints": {"minimum_exclusive": 0.0}},
    ],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_thermistor,
)
