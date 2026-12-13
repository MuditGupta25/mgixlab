from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.schottky_diode.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="semiconductor.schottky_diode",
    name="Schottky Diode (1N5819)",
    category="semiconductor",
    ports=[
        PortSpec("anode", "ANODE"),
        PortSpec("cathode", "CATHODE"),
    ],
    parameters=[{'id': 'forward_voltage', 'data_type': 'number', 'default': 0.32}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
