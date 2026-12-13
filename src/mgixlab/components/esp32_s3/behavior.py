from mgixlab.components._mcu_common import _eval_mcu_core


def eval_esp32_s3(ctx, comp, state):
    _eval_mcu_core(
        comp, state,
        gnd_pins=["gnd", "gnd2", "gnd3", "gnd4"],
        vcc_pin="3v3",
        rail_5v_pins=["5v"],
        rail_3v3_pins=["3v3", "3v3_2"],
        reset_pin="rst",
        v_logic=float(comp.parameters.get("logic_voltage", 3.3)),
    )
