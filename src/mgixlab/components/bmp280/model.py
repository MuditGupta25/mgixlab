from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.bmp280.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.bmp280",
    name="BMP280 Pressure/Temp Sensor",
    category="sensor",
    ports=[
        PortSpec("vcc", "VCC"),
        PortSpec("gnd", "GND"),
        PortSpec("scl", "SCL"),
        PortSpec("sda", "SDA"),
        PortSpec("csb", "CSB"),
        PortSpec("sdo", "SDO"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_component,
)
