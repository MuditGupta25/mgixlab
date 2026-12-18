from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.vl53l0x.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.vl53l0x",
    name="VL53L0X ToF Laser Distance Sensor",
    category="sensor",
    ports=[
        PortSpec("vcc", "VCC", aliases=["vin"]),
        PortSpec("gnd", "GND"),
        PortSpec("scl", "SCL"),
        PortSpec("sda", "SDA"),
        PortSpec("gpio1", "GPIO1", aliases=["int"]),
        PortSpec("xshut", "XSHUT", aliases=["sht"]),
    ],
    parameters=[
        {"id": "distance_mm", "data_type": "number", "default": 250.0},
        {"id": "i2c_address", "data_type": "number", "default": 41},
    ],
    capabilities={"behavioral_ic": True, "component_family": "tof_sensor"},
    behavioral_handler=eval_component,
    description="I2C Time-of-Flight laser ranging sensor (30-2000mm).",
)
