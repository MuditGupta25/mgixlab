from mgixlab.components._mcu_common import _eval_mcu_core


def eval_esp32_nodemcu(ctx, comp, state):
    _eval_mcu_core(
        comp, state,
        gnd_pins=["gnd", "gnd2", "gnd3"],
        vcc_pin="3v3",
        rail_5v_pins=["5v"],
        rail_3v3_pins=["3v3"],
        reset_pin="en",
        v_logic=float(comp.parameters.get("logic_voltage", 3.3)),
    )
