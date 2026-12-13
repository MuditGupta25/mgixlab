from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.ds3231.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="ic.ds3231",
    name="DS3231 Precision RTC",
    category="ic",
    ports=[
        PortSpec("32k", "32K"),
        PortSpec("sqw", "SQW"),
        PortSpec("scl", "SCL"),
        PortSpec("sda", "SDA"),
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
