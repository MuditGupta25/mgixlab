from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.logic_gate.behavior import eval_logic_gate

BUNDLE = ComponentBundle(
    model_id="digital.logic_gate",
    name="2-Input Logic Gate",
    category="digital",
    aliases=["logic.gate"],
    ports=[
        PortSpec("a", "Input A", interface="digital", direction="input"),
        PortSpec("b", "Input B", interface="digital", direction="input"),
        PortSpec("y", "Output Y", interface="digital", direction="output"),
    ],
    parameters=[
        {"id": "gate_type", "data_type": "string", "default": "AND"},
        {"id": "vcc", "data_type": "number", "default": 5.0},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_logic_gate,
)
