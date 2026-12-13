from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.trimmer_pot.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.trimmer_pot",
    name="Trimmer Potentiometer",
    category="passive",
    ports=[
        PortSpec("1", "1"),
        PortSpec("2", "WIPER"),
        PortSpec("3", "3"),
    ],
    parameters=[{'id': 'resistance', 'data_type': 'number', 'default': 10000.0}, {'id': 'position', 'data_type': 'number', 'default': 0.5}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
