from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.esp32_c3_supermini.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="mcu.esp32_c3_supermini",
    name="ESP32-C3 SuperMini",
    category="mcu",
    ports=[
        PortSpec("5v", "5V", aliases=["vin", "vbus"]),
        PortSpec("gnd", "GND", aliases=["g"]),
        PortSpec("3v3", "3V3", aliases=["vcc"]),
        PortSpec("gpio4", "GP4", aliases=["d4", "4"]),
        PortSpec("gpio3", "GP3", aliases=["d3", "3"]),
        PortSpec("gpio2", "GP2", aliases=["d2", "2"]),
        PortSpec("gpio1", "GP1", aliases=["d1", "1"]),
        PortSpec("gpio0", "GP0", aliases=["d0", "0"]),
        PortSpec("gpio5", "GP5", aliases=["d5", "5"]),
        PortSpec("gpio6", "GP6", aliases=["d6", "6"]),
        PortSpec("gpio7", "GP7", aliases=["d7", "7"]),
        PortSpec("gpio8", "GP8", aliases=["d8", "8"]),
        PortSpec("gpio9", "GP9", aliases=["d9", "9"]),
        PortSpec("gpio10", "GP10", aliases=["d10", "10"]),
        PortSpec("gpio20", "RX/20", aliases=["rx", "20"]),
        PortSpec("gpio21", "TX/21", aliases=["tx", "21"]),
    ],
    parameters=[{"id": "supply_voltage", "data_type": "number", "default": 3.3}],
    capabilities={"behavioral_ic": True, "component_family": "mcu_breakout"},
    behavioral_handler=eval_component,
    description="Compact RISC-V Wi-Fi/BLE ESP32-C3 SuperMini breakout board.",
)
