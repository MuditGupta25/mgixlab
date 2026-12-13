from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.uart.behavior import eval_uart

BUNDLE = ComponentBundle(
    model_id="communication.uart",
    name="USB-to-UART Serial Adapter",
    category="communication",
    aliases=["interface.uart"],
    ports=[
        PortSpec("vcc", "5V Power", interface="power", direction="bidirectional"),
        PortSpec("3v3", "3.3V Regulator Output", interface="power", direction="output"),
        PortSpec("gnd", "Ground", interface="ground", direction="input"),
        PortSpec("tx", "Transmit Data (TXD)", interface="digital", direction="output"),
        PortSpec("rx", "Receive Data (RXD)", interface="digital", direction="input"),
    ],
    parameters=[{"id": "baud_rate", "data_type": "number", "default": 9600}],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_uart,
)
