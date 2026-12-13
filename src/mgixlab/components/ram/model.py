from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.ram.behavior import eval_ram

_ADDR_PINS = [PortSpec(f"a{i}", f"Address A{i}", interface="digital", direction="input") for i in range(1, 15)]
_IO_PINS = [PortSpec(f"io{i}", f"Data I/O {i}", interface="digital", direction="bidirectional") for i in range(1, 8)]

BUNDLE = ComponentBundle(
    model_id="ic.ram",
    name="Static RAM (32Kx8 SRAM)",
    category="ic",
    aliases=["memory.ram"],
    ports=[
        PortSpec("vcc", "Supply VCC", interface="power", direction="input"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("cs", "Chip Select (/CS)", interface="digital", direction="input"),
        PortSpec("oe", "Output Enable (/OE)", interface="digital", direction="input"),
        PortSpec("we", "Write Enable (/WE)", interface="digital", direction="input"),
        PortSpec("addr", "Address A0 / Bus", interface="digital", direction="input", aliases=["address"]),
        PortSpec("data", "Data I/O 0 / Bus", interface="digital", direction="bidirectional"),
        PortSpec("control", "Control Bus", interface="digital", direction="input"),
        *_ADDR_PINS,
        *_IO_PINS,
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_ram,
)
