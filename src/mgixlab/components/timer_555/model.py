from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.timer_555.behavior import eval_timer_555

BUNDLE = ComponentBundle(
    model_id="ic.timer_555",
    name="555 Precision Timer",
    category="ic",
    aliases=["ic.ne555", "timer.555"],
    ports=[
        PortSpec("gnd", "Ground (Pin 1)", interface="ground", direction="input"),
        PortSpec("trig", "Trigger (Pin 2)", interface="analog", direction="input"),
        PortSpec("out", "Output (Pin 3)", interface="digital", direction="output"),
        PortSpec("reset", "Reset (Pin 4)", interface="digital", direction="input"),
        PortSpec("ctrl", "Control Voltage (Pin 5)", interface="analog"),
        PortSpec("thresh", "Threshold (Pin 6)", interface="analog", direction="input"),
        PortSpec("disch", "Discharge (Pin 7)", interface="open_collector"),
        PortSpec("vcc", "Supply VCC (Pin 8)", interface="power", direction="input"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_timer_555,
)
