from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.glass_fuse.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.glass_fuse",
    name="Glass Cartridge Fuse",
    category="passive",
    ports=[
        PortSpec("a", "1"),
        PortSpec("b", "2"),
    ],
    parameters=[{'id': 'rating_a', 'data_type': 'number', 'default': 1.0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
