from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.pi_camera.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="sensor.pi_camera",
    name="Pi Camera Module (CSI)",
    category="sensor",
    ports=[
        PortSpec("vcc", "3V3", aliases=["3v3"]),
        PortSpec("gnd", "GND"),
        PortSpec("scl", "SCL"),
        PortSpec("sda", "SDA"),
        PortSpec("csi", "CSI"),
    ],
    parameters=[
        {"id": "active", "data_type": "number", "default": 0},
        {"id": "fps", "data_type": "number", "default": 30},
    ],
    capabilities={"behavioral_ic": True, "component_family": "camera_sensor"},
    behavioral_handler=eval_component,
    description="MIPI CSI-2 camera sensor module with I2C control lines.",
)
