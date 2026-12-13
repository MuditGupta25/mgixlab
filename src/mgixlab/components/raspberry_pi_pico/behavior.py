from mgixlab.components._mcu_common import _eval_mcu_core, _tie_rails


def eval_raspberry_pi_pico(ctx, comp, state):
    _tie_rails(state, ["vbus", "vsys"])
    _eval_mcu_core(
        comp, state,
        gnd_pins=["gnd", "gnd2", "gnd3", "gnd4", "gnd5", "gnd6", "gnd7", "agnd", "dbg_gnd"],
        vcc_pin="3v3",
        rail_5v_pins=["vbus", "vsys"],
        rail_3v3_pins=["3v3", "adc_vref"],
        reset_pin="run",
        v_logic=float(comp.parameters.get("logic_voltage", 3.3)),
    )
