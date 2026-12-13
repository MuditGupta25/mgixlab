from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.tm1637.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="display.tm1637",
    name="TM1637 4-Digit Display",
    category="display",
    ports=[
        PortSpec("clk", "CLK"),
        PortSpec("dio", "DIO"),
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
