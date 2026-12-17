from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.hx711.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.hx711",
    name="HX711 Load Cell Amplifier",
    category="sensor",
    ports=[
        PortSpec("gnd", "GND"),
        PortSpec("dt", "DT"),
        PortSpec("sck", "SCK"),
        PortSpec("vcc", "VCC"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
