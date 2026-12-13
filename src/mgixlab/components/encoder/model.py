from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.encoder.behavior import eval_encoder

BUNDLE = ComponentBundle(
    model_id="sensor.encoder",
    name="Rotary Quadrature Encoder (KY-040)",
    category="sensor",
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("clk", "Quadrature Channel A (CLK)", interface="digital", direction="output", aliases=["out_a"]),
        PortSpec("dt", "Quadrature Channel B (DT)", interface="digital", direction="output", aliases=["out_b"]),
        PortSpec("sw", "Push Switch (SW)", interface="digital", direction="output"),
        PortSpec("shaft", "Mechanical Shaft", domain="mechanical"),
    ],
    parameters=[
        {"id": "rpm", "data_type": "number", "default": 60.0},
        {"id": "ppr", "data_type": "number", "default": 20},
        {"id": "pressed", "data_type": "boolean", "default": False},
    ],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_encoder,
)
