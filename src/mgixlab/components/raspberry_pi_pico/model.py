from mgixlab.components._base import ComponentBundle, PortSpec
from mgixlab.components.raspberry_pi_pico.behavior import eval_raspberry_pi_pico

_DIG = [PortSpec(f"gp{i}", f"GP{i}", interface="digital", direction="bidirectional") for i in range(23)] + [
    PortSpec("gp25", "GP25 (Onboard LED)", interface="digital", direction="output"),
]
_ANA = [
    PortSpec("gp26", "GP26 (ADC0)", interface="analog", direction="input"),
    PortSpec("gp27", "GP27 (ADC1)", interface="analog", direction="input"),
    PortSpec("gp28", "GP28 (ADC2)", interface="analog", direction="input"),
]

BUNDLE = ComponentBundle(
    model_id="mcu.raspberry_pi_pico",
    name="Raspberry Pi Pico (RP2040)",
    category="microcontroller",
    aliases=["mcu.raspberry_pi"],
    ports=[
        PortSpec("3v3", "3V3 (OUT)", interface="power"),
        PortSpec("vbus", "VBUS (5V USB)", interface="power", direction="input"),
        PortSpec("vsys", "VSYS (1.8V-5.5V)", interface="power"),
        PortSpec("3v3_en", "3V3_EN", interface="digital", direction="input"),
        PortSpec("adc_vref", "ADC_VREF", interface="analog"),
        PortSpec("gnd", "GND", interface="ground"),
        PortSpec("gnd2", "GND2", interface="ground"),
        PortSpec("gnd3", "GND3", interface="ground"),
        PortSpec("gnd4", "GND4", interface="ground"),
        PortSpec("gnd5", "GND5", interface="ground"),
        PortSpec("gnd6", "GND6", interface="ground"),
        PortSpec("gnd7", "GND7", interface="ground"),
        PortSpec("agnd", "AGND", interface="ground"),
        PortSpec("dbg_gnd", "DEBUG GND", interface="ground"),
        PortSpec("run", "RUN (Reset)", interface="digital", direction="input"),
        PortSpec("swclk", "SWCLK (Debug Clock)", interface="digital", direction="input"),
        PortSpec("swdio", "SWDIO (Debug Data)", interface="digital", direction="bidirectional"),
        *_DIG,
        *_ANA,
    ],
    parameters=[
        {"id": "logic_voltage", "data_type": "number", "default": 3.3},
        {"id": "firmware", "data_type": "string", "default": ""},
    ],
    capabilities={"mcu_model": True, "vcc_port": "3v3", "gnd_port": "gnd", "clock_mhz": 133},
    mcu_handler=eval_raspberry_pi_pico,
)
