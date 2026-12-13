from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.d_flipflop.behavior import eval_d_flipflop

BUNDLE = ComponentBundle(
    model_id="ic.d_flipflop",
    name="Dual D-Type Flip-Flop (74HC74)",
    category="ic",
    aliases=["logic.d_flipflop", "digital.d_flipflop"],
    ports=[
        PortSpec("clr1", "1CLR (Active Low)", interface="digital", direction="input", aliases=["1clr", "clr"]),
        PortSpec("d", "1D Data Input", interface="digital", direction="input", aliases=["1d", "d1"]),
        PortSpec("clk", "1CLK Clock Input", interface="digital", direction="input", aliases=["1clk", "clk1"]),
        PortSpec("pre1", "1PRE (Active Low)", interface="digital", direction="input", aliases=["1pre", "pre"]),
        PortSpec("q", "1Q Output", interface="digital", direction="output", aliases=["1q", "q1"]),
        PortSpec("q_bar", "1Q_BAR Output", interface="digital", direction="output", aliases=["qn", "1q_bar", "1qn", "q1_bar", "q1n"]),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("q2_bar", "2Q_BAR Output", interface="digital", direction="output", aliases=["2q_bar", "2qn", "q2n"]),
        PortSpec("q2", "2Q Output", interface="digital", direction="output", aliases=["2q"]),
        PortSpec("pre2", "2PRE (Active Low)", interface="digital", direction="input", aliases=["2pre"]),
        PortSpec("clk2", "2CLK Clock Input", interface="digital", direction="input", aliases=["2clk"]),
        PortSpec("d2", "2D Data Input", interface="digital", direction="input", aliases=["2d"]),
        PortSpec("clr2", "2CLR (Active Low)", interface="digital", direction="input", aliases=["2clr"]),
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_d_flipflop,
)
