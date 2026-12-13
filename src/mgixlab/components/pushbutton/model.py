from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.pushbutton.behavior import stamp_pushbutton

BUNDLE = ComponentBundle(
    model_id="switch.pushbutton",
    name="Tactile Pushbutton (NO)",
    category="switch",
    aliases=["switch.push_button_no", "switch.push_button"],
    ports=[
        PortSpec("a", "Pin A1"),
        PortSpec("a2", "Pin A2 (tied to A1)"),
        PortSpec("b", "Pin B1"),
        PortSpec("b2", "Pin B2 (tied to B1)"),
    ],
    parameters=[{"id": "pressed", "data_type": "boolean", "default": False}],
    capabilities={"spice_element": "S"},
    spice_handler=stamp_pushbutton,
)
