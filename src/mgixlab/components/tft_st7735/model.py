from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.tft_st7735.behavior import eval_component

BUNDLE = ComponentBundle(
    model_id="display.tft_st7735",
    name='ST7735 1.8" TFT SPI Display',
    category="display",
    ports=[
        PortSpec("gnd", "GND"),
        PortSpec("vcc", "VCC", aliases=["vin"]),
        PortSpec("scl", "SCL", aliases=["sck", "clk"]),
        PortSpec("sda", "SDA", aliases=["mosi", "din"]),
        PortSpec("res", "RES", aliases=["rst", "reset"]),
        PortSpec("dc", "DC", aliases=["a0"]),
        PortSpec("cs", "CS"),
        PortSpec("blk", "BLK", aliases=["led", "bl"]),
    ],
    parameters=[
        {"id": "backlight", "data_type": "number", "default": 1},
        {"id": "test_pattern", "data_type": "number", "default": 1},
    ],
    capabilities={"behavioral_ic": True, "component_family": "tft_display"},
    behavioral_handler=eval_component,
    description="128x160 RGB SPI TFT LCD module driven by ST7735 controller.",
)
