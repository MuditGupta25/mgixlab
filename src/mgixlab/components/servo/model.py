from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.servo.behavior import eval_servo

BUNDLE = ComponentBundle(
    model_id="actuator.servo",
    name="Standard Hobby Servo (SG90)",
    category="actuator",
    aliases=["actuator.servo_sg90"],
    ports=[
        PortSpec("vcc", "Power VCC", interface="power", direction="input", aliases=["power"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input", aliases=["ground"]),
        PortSpec("signal", "PWM Control Signal", interface="digital", direction="input"),
    ],
    parameters=[{"id": "initial_angle", "data_type": "number", "default": 90.0}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_servo,
)
