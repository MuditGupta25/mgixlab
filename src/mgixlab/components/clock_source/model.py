from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.clock_source.behavior import eval_clock_source

BUNDLE = ComponentBundle(
    model_id="source.clock",
    name="Clock Generator",
    category="source",
    aliases=["digital.clock"],
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("en", "Enable", interface="digital", direction="input"),
        PortSpec("out", "Clock Output", interface="digital", direction="output"),
    ],
    parameters=[
        {"id": "frequency", "data_type": "number", "default": 1000.0, "constraints": {"minimum_exclusive": 0.0}},
        {"id": "duty_cycle", "data_type": "number", "default": 0.5, "constraints": {"minimum": 0.0, "maximum": 1.0}},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_clock_source,
)
