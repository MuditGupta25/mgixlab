from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.microsd_module.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="interface.microsd_module",
    name="MicroSD SPI Card Module",
    category="interface",
    ports=[
        PortSpec("cs", "CS"),
        PortSpec("sck", "SCK"),
        PortSpec("mosi", "MOSI"),
        PortSpec("miso", "MISO"),
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
