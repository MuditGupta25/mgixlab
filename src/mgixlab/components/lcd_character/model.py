from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.lcd_character.behavior import eval_lcd_16x2

BUNDLE = ComponentBundle(
    model_id="display.lcd_character",
    name="Character LCD Module (Parallel / I2C)",
    category="display",
    ports=[
        PortSpec("gnd", "Ground (VSS)", interface="ground", direction="input"),
        PortSpec("vcc", "Supply VCC (VDD)", interface="power", direction="input"),
        PortSpec("vo", "Contrast Adjust (V0)", interface="analog", direction="input"),
        PortSpec("rs", "Register Select (RS)", interface="digital", direction="input"),
        PortSpec("rw", "Read/Write (R/W)", interface="digital", direction="input"),
        PortSpec("en", "Enable Strobe (E)", interface="digital", direction="input"),
        PortSpec("d0", "Data Bit 0", interface="digital", direction="bidirectional"),
        PortSpec("d1", "Data Bit 1", interface="digital", direction="bidirectional"),
        PortSpec("d2", "Data Bit 2", interface="digital", direction="bidirectional"),
        PortSpec("d3", "Data Bit 3", interface="digital", direction="bidirectional"),
        PortSpec("d4", "Data Bit 4", interface="digital", direction="bidirectional"),
        PortSpec("d5", "Data Bit 5", interface="digital", direction="bidirectional"),
        PortSpec("d6", "Data Bit 6", interface="digital", direction="bidirectional"),
        PortSpec("d7", "Data Bit 7", interface="digital", direction="bidirectional"),
        PortSpec("led_a", "Backlight Anode (LED+)", interface="power", direction="input"),
        PortSpec("led_k", "Backlight Cathode (LED-)", interface="ground", direction="input"),
        PortSpec("scl", "I2C Clock (SCL)", interface="digital", direction="input"),
        PortSpec("sda", "I2C Data (SDA)", interface="digital", direction="bidirectional"),
        PortSpec("control", "Control Bus", interface="digital", direction="input"),
        PortSpec("data", "Data Bus", interface="digital", direction="bidirectional"),
    ],
    parameters=[],
    capabilities={"behavioral_ic": True},
    behavioral_handler=eval_lcd_16x2,
)
