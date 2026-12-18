from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.tb6612fng.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="driver.tb6612fng",
    name="TB6612FNG Dual Motor Driver",
    category="driver",
    ports=[
        PortSpec("vm", "VM", aliases=["vmot", "vms"]),
        PortSpec("vcc", "VCC", aliases=["vdd", "3v3", "5v"]),
        PortSpec("gnd", "GND", aliases=["gnd1"]),
        PortSpec("ao1", "AO1", aliases=["a01"]),
        PortSpec("ao2", "AO2", aliases=["a02"]),
        PortSpec("bo2", "BO2", aliases=["b02"]),
        PortSpec("bo1", "BO1", aliases=["b01"]),
        PortSpec("gnd2", "GND2"),
        PortSpec("pwma", "PWMA"),
        PortSpec("ain2", "AIN2"),
        PortSpec("ain1", "AIN1"),
        PortSpec("stby", "STBY"),
        PortSpec("bin1", "BIN1"),
        PortSpec("bin2", "BIN2"),
        PortSpec("pwmb", "PWMB"),
        PortSpec("gnd3", "GND3"),
    ],
    capabilities={"domain": "analog", "behavioral_ic": True, "ic_family": "motor_driver"},
    behavioral_handler=eval_component,
    description="Dual H-bridge MOSFET DC motor driver breakout (1.2A continuous / channel).",
)
