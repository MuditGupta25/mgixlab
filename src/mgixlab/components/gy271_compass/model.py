from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.gy271_compass.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.gy271_compass",
    name="GY-271 3-Axis Digital Compass",
    category="sensor",
    ports=[
        PortSpec("vcc", "VCC", aliases=["vin"]),
        PortSpec("gnd", "GND"),
        PortSpec("scl", "SCL"),
        PortSpec("sda", "SDA"),
        PortSpec("drdy", "DRDY"),
    ],
    parameters=[
        {"id": "heading_deg", "data_type": "number", "default": 0.0},
        {"id": "i2c_address", "data_type": "number", "default": 13},
    ],
    capabilities={"behavioral_ic": True, "component_family": "compass_sensor"},
    behavioral_handler=eval_component,
    description="3-axis I2C magnetometer compass module (QMC5883L / HMC5883L).",
)
