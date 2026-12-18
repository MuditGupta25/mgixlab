from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.lm2596_buck.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="power.lm2596_buck",
    name="LM2596 DC-DC Buck Converter",
    category="source",
    ports=[
        PortSpec("in_pos", "IN+", aliases=["vin", "in+"]),
        PortSpec("in_neg", "IN-", aliases=["gnd_in", "in-"]),
        PortSpec("out_pos", "OUT+", aliases=["vout", "out+"]),
        PortSpec("out_neg", "OUT-", aliases=["gnd_out", "out-"]),
    ],
    parameters=[
        {"id": "vout_target", "data_type": "number", "default": 5.0},
        {"id": "dropout", "data_type": "number", "default": 1.2},
        {"id": "efficiency", "data_type": "number", "default": 0.92},
    ],
    capabilities={"domain": "analog", "behavioral_ic": True, "ic_family": "regulator"},
    behavioral_handler=eval_component,
    description="Adjustable LM2596 step-down DC-DC buck regulator module.",
)
