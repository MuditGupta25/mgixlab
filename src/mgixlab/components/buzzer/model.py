from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.buzzer.behavior import stamp_buzzer

BUNDLE = ComponentBundle(
    model_id="actuator.buzzer",
    name="Piezo / Active Buzzer",
    category="actuator",
    aliases=["actuator.piezo_buzzer", "actuator.active_buzzer"],
    ports=[
        PortSpec("positive", "Positive (+)", aliases=["a"]),
        PortSpec("negative", "Negative (-)", aliases=["b"]),
    ],
    parameters=[{"id": "resistance", "data_type": "number", "default": 42.0, "constraints": {"minimum_exclusive": 0.0}}],
    capabilities={"spice_element": "R"},
    spice_handler=stamp_buzzer,
)
