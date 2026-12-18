from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.lipo_3s.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="source.lipo_3s",
    name="3S LiPo Battery Pack (11.1V)",
    category="source",
    ports=[
        PortSpec("positive", "XT60 +", aliases=["pos"]),
        PortSpec("negative", "XT60 -", aliases=["neg"]),
        PortSpec("bal_neg", "B-", aliases=["b0"]),
        PortSpec("bal_1", "B1", aliases=["b1"]),
        PortSpec("bal_2", "B2", aliases=["b2"]),
        PortSpec("bal_pos", "B+", aliases=["b3"]),
    ],
    parameters=[
        {"id": "voltage", "data_type": "number", "default": 11.1},
        {"id": "internal_resistance", "data_type": "number", "default": 0.03},
        {"id": "capacity_mah", "data_type": "number", "default": 2200.0},
    ],
    capabilities={"behavioral_ic": True, "component_family": "battery"},
    behavioral_handler=eval_component,
    description="3-cell LiPo pack (11.1V nominal) with XT60 power output and balance taps.",
)
