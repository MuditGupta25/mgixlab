from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.slide_potentiometer.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="passive.slide_potentiometer",
    name="Slide Potentiometer",
    category="passive",
    ports=[
        PortSpec("1", "A (1)", aliases=["a"]),
        PortSpec("2", "Wiper (2)", aliases=["wiper", "w"]),
        PortSpec("3", "B (3)", aliases=["b"]),
    ],
    parameters=[
        {"id": "resistance", "data_type": "number", "default": 10000.0},
        {"id": "position", "data_type": "number", "default": 0.5},
    ],
    capabilities={"behavioral_ic": True, "component_family": "slide_potentiometer"},
    behavioral_handler=eval_component,
    description="Linear horizontal slide potentiometer.",
)
