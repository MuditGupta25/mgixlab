from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.tantalum_capacitor.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.tantalum_capacitor",
    name="Tantalum Capacitor",
    category="passive",
    ports=[
        PortSpec("positive", "+"),
        PortSpec("negative", "-"),
    ],
    parameters=[{'id': 'capacitance', 'data_type': 'number', 'default': 1e-05}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
