from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.resistor.behavior import stamp_resistor

BUNDLE = ComponentBundle(
    model_id="passive.resistor",
    name="Resistor",
    category="passive",
    ports=[
        PortSpec("1", "Terminal 1", aliases=["a"]),
        PortSpec("2", "Terminal 2", aliases=["b"]),
    ],
    parameters=[{"id": "resistance", "data_type": "number", "required": True, "constraints": {"minimum_exclusive": 0.0}}],
    capabilities={"spice_element": "R", "ideal_linear": True},
    spice_handler=stamp_resistor,
)
