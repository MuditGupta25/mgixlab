from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.varistor_mov.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.varistor_mov",
    name="Metal Oxide Varistor (MOV)",
    category="passive",
    ports=[
        PortSpec("a", "1"),
        PortSpec("b", "2"),
    ],
    parameters=[{'id': 'clamping_voltage', 'data_type': 'number', 'default': 18.0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
