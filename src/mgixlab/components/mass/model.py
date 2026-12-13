from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.mass.behavior import stamp_mass

BUNDLE = ComponentBundle(
    model_id="mechanical.mass",
    name="Translational Mass",
    category="mechanical",
    ports=[
        PortSpec("a", "Node A", domain="mechanical", aliases=["mechanical"]),
        PortSpec("b", "Reference Node B", domain="mechanical"),
    ],
    parameters=[{"id": "mass", "data_type": "number", "default": 1.0, "constraints": {"minimum_exclusive": 0.0}}],
    capabilities={"mechanical_element": "M"},
    spice_handler=stamp_mass,
)
