from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.max7219_matrix.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="display.max7219_matrix",
    name="MAX7219 8x8 LED Matrix",
    category="display",
    ports=[
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
        PortSpec("din", "DIN"),
        PortSpec("cs", "CS"),
        PortSpec("clk", "CLK"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
