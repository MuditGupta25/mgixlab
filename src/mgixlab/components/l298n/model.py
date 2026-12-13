from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.l298n.behavior import eval_l298n

BUNDLE = ComponentBundle(
    model_id="driver.l298n",
    name="L298N Dual H-Bridge Motor Driver",
    category="driver",
    aliases=["ic.l298n"],
    ports=[
        PortSpec("vms", "Motor Supply (VMS / 12V)", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("5v", "Logic Supply (5V)", interface="power", direction="input", aliases=["v5"]),
        PortSpec("ena", "Channel A Enable (PWM)", interface="digital", direction="input"),
        PortSpec("in1", "Input 1", interface="digital", direction="input"),
        PortSpec("in2", "Input 2", interface="digital", direction="input"),
        PortSpec("out1", "Motor A Output 1", interface="power", direction="output"),
        PortSpec("out2", "Motor A Output 2", interface="power", direction="output"),
        PortSpec("in3", "Input 3", interface="digital", direction="input"),
        PortSpec("in4", "Input 4", interface="digital", direction="input"),
        PortSpec("enb", "Channel B Enable (PWM)", interface="digital", direction="input"),
        PortSpec("out3", "Motor B Output 3", interface="power", direction="output"),
        PortSpec("out4", "Motor B Output 4", interface="power", direction="output"),
    ],
    parameters=[
        {"id": "saturation_drop", "data_type": "number", "default": 1.4},
        {"id": "on_resistance", "data_type": "number", "default": 0.6},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_l298n,
)
