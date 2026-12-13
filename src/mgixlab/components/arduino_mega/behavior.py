from mgixlab.components._mcu_common import _eval_mcu_core


def eval_arduino_mega(ctx, comp, state):
    _eval_mcu_core(
        comp, state,
        gnd_pins=["gnd", "gnd1", "gnd2", "gnd_r1", "gnd_r2"],
        vcc_pin="5v",
        rail_5v_pins=["5v", "5v_r1", "5v_r2", "ioref"],
        rail_3v3_pins=["3v3"],
        reset_pin="reset",
        v_logic=float(comp.parameters.get("logic_voltage", 5.0)),
    )
