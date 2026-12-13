from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.antenna.behavior import stamp_antenna

BUNDLE = ComponentBundle(
    model_id="rf.antenna",
    name="RF Antenna (50 Ohm)",
    category="rf",
    ports=[
        PortSpec("signal", "RF Signal / Feed", aliases=["feed"]),
        PortSpec("gnd", "Ground Counterpoise", aliases=["ground"]),
    ],
    parameters=[
        {"id": "impedance", "data_type": "number", "default": 50.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "rx_voltage", "data_type": "number", "default": 0.0},
    ],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_antenna,
)
