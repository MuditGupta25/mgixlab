from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.opamp.behavior import eval_opamp

BUNDLE = ComponentBundle(
    model_id="ic.opamp",
    name="Operational Amplifier (General)",
    category="ic",
    ports=[
        PortSpec("offset_n1", "Offset Null 1", interface="analog"),
        PortSpec("in_neg", "Inverting Input (-)", interface="analog", direction="input", aliases=["inverting"]),
        PortSpec("in_pos", "Non-Inverting Input (+)", interface="analog", direction="input", aliases=["non_inverting"]),
        PortSpec("vee", "Negative Supply (V-)", interface="power", direction="input", aliases=["negative_supply", "v_neg"]),
        PortSpec("offset_n2", "Offset Null 2", interface="analog"),
        PortSpec("out", "Output", interface="analog", direction="output", aliases=["output"]),
        PortSpec("vcc", "Positive Supply (V+)", interface="power", direction="input", aliases=["positive_supply", "v_pos"]),
        PortSpec("nc", "No Connect", interface="nc"),
    ],
    parameters=[
        {"id": "open_loop_gain", "data_type": "number", "default": 2e5},
        {"id": "input_resistance", "data_type": "number", "default": 2e6},
        {"id": "output_resistance", "data_type": "number", "default": 75.0},
        {"id": "input_offset_voltage", "data_type": "number", "default": 0.0},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_opamp,
)
