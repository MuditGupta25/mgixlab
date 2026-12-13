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
        PortSpec("e_plus", "E+"),
        PortSpec("e_minus", "E-"),
        PortSpec("a_minus", "A-"),
        PortSpec("a_plus", "A+"),
        PortSpec("b_minus", "B-"),
        PortSpec("b_plus", "B+"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
