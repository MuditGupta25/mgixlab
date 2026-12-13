from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.relay_5v.behavior import eval_relay_5v

BUNDLE = ComponentBundle(
    model_id="switch.relay_5v",
    name="5V SPDT Relay Module",
    category="switch",
    aliases=["switch.relay"],
    ports=[
        PortSpec("vcc", "Coil VCC", interface="power", direction="input"),
        PortSpec("gnd", "Coil GND", interface="ground", direction="input"),
        PortSpec("in", "Control Signal IN", interface="digital", direction="input"),
        PortSpec("com", "Common Contact"),
        PortSpec("no", "Normally Open"),
        PortSpec("nc", "Normally Closed"),
    ],
    parameters=[
        {"id": "coil_resistance", "data_type": "number", "default": 70.0},
        {"id": "active_low", "data_type": "boolean", "default": False},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_relay_5v,
)
