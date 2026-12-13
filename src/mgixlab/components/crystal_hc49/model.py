from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.crystal_hc49.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.crystal_hc49",
    name="Quartz Crystal (16MHz HC-49)",
    category="passive",
    ports=[
        PortSpec("xin", "X1"),
        PortSpec("xout", "X2"),
    ],
    parameters=[{'id': 'frequency_hz', 'data_type': 'number', 'default': 16000000.0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
