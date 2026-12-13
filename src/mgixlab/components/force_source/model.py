from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.force_source.behavior import stamp_force_source

BUNDLE = ComponentBundle(
    model_id="source.force",
    name="Force Source",
    category="mechanical",
    aliases=["mechanical.force_source"],
    ports=[
        PortSpec("a", "Terminal A", domain="mechanical", direction="output"),
        PortSpec("b", "Terminal B", domain="mechanical", direction="output"),
    ],
    parameters=[{"id": "force", "data_type": "number", "default": 1.0}],
    capabilities={"mechanical_element": "F"},
    spice_handler=stamp_force_source,
)
