import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mgixlab.components import discover_component_bundles

NEW_BUNDLE_IDS = [
    "sensor.ttp223",
    "switch.limit",
    "switch.rocker",
    "passive.slide_potentiometer",
    "source.battery_18650",
    "driver.tb6612fng",
    "sensor.vl53l0x",
    "sensor.gy271_compass",
    "source.lipo_3s",
    "power.lm2596_buck",
    "sensor.pi_camera",
    "mcu.esp32_c3_supermini",
    "display.tft_st7735",
    "actuator.bldc_motor",
    "robotics.wheel",
]


def _run_ngspice_op(netlist: str, nodes: list[str]) -> dict[str, float]:
    print_list = " ".join(f"v({n})" for n in nodes)
    full_netlist = (
        f"{netlist.strip()}\n"
        ".control\n"
        "op\n"
        f"print {print_list}\n"
        "quit\n"
        ".endc\n"
        ".end\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as tf:
        tf.write(full_netlist)
        cir_path = pathlib.Path(tf.name)
    try:
        proc = subprocess.run(
            ["ngspice", "-b", str(cir_path)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert proc.returncode == 0, f"ngspice failed:\n{proc.stdout}\n{proc.stderr}"
        results = {}
        for n in nodes:
            pat = rf"v\({re.escape(n)}\)\s*=\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"
            m = re.search(pat, proc.stdout, re.IGNORECASE)
            assert m, f"Could not find v({n}) in ngspice output:\n{proc.stdout}"
            results[n] = float(m.group(1))
        return results
    finally:
        cir_path.unlink(missing_ok=True)


def test_all_15_new_bundles_registered_and_wired():
    found = discover_component_bundles(reload=True)
    ic_src = (ROOT / "src/mgixlab/engines/analog/ic_models.py").read_text()
    vs_src = (ROOT / "src/mgixlab/engines/multiphysics/visual_state.py").read_text()

    for mid in NEW_BUNDLE_IDS:
        assert mid in found, f"Missing bundle: {mid}"
        assert found[mid].all_port_ids(), f"{mid} has no ports"
        assert f'if mid == "{mid}":' in ic_src, f"{mid} missing in ic_models.py"
        assert f'model_id == "{mid}"' in vs_src, f"{mid} missing in visual_state.py"


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
@pytest.mark.parametrize("vin,expected_min,expected_max", [(12.0, 4.9, 5.1), (4.0, 2.6, 3.0)])
def test_lm2596_buck_regulation_and_dropout(vin: float, expected_min: float, expected_max: float):
    netlist = f"""
* LM2596 Buck Smoke Test
Vin in_p 0 DC {vin}
Rgnd out_n 0 0.01
Riq in_p 0 10000
Bvav vav 0 V=0.5*((V(in_p)-1.2)+sqrt((V(in_p)-1.2)*(V(in_p)-1.2)+0.0025))
Breg out_drv out_n V=0.5*(V(vav)+5.0-sqrt((V(vav)-5.0)*(V(vav)-5.0)+0.0025))*0.5*(1.0+tanh(6.0*(V(in_p)-2.2)))
Rout out_drv out_p 0.2
Rload out_p out_n 100
"""
    res = _run_ngspice_op(netlist, ["out_p"])
    assert expected_min < res["out_p"] < expected_max


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
def test_lipo_3s_cell_taps_and_total_voltage():
    netlist = """
* 3S LiPo Smoke Test
Vcell1 c1 0 DC 3.7
Vcell2 c2 c1 DC 3.7
Vcell3 c3 c2 DC 3.7
Resr pos c3 0.03
Rload pos 0 100
"""
    res = _run_ngspice_op(netlist, ["c1", "c2", "pos"])
    assert abs(res["c1"] - 3.7) < 0.05
    assert abs(res["c2"] - 7.4) < 0.05
    assert abs(res["pos"] - 11.1) < 0.05


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
@pytest.mark.parametrize("stby_v,expected_active", [(5.0, True), (0.0, False)])
def test_tb6612fng_active_and_standby(stby_v: float, expected_active: bool):
    netlist = f"""
* TB6612FNG Smoke Test
Vvm vm 0 DC 12
Vvcc vcc 0 DC 5
Vstby stby 0 DC {stby_v}
Vpwma pwma 0 DC 5
Vain1 ain1 0 DC 5
Vain2 ain2 0 DC 0
Bpwr pwr 0 V=0.5*(1.0+tanh(10.0*(V(vcc)-2.0)))
Bstby stby_ok 0 V=0.5*(1.0+tanh(15.0*(V(stby)-1.4)))
Bpwm pwm_ok 0 V=0.5*(1.0+tanh(15.0*(V(pwma)-1.4)))
Ba1 a1_hi 0 V=0.5*(1.0+tanh(15.0*(V(ain1)-1.4)))
Ba2 a2_hi 0 V=0.5*(1.0+tanh(15.0*(V(ain2)-1.4)))
Bao1 ao1_drv 0 V=V(vm)*V(pwr)*V(stby_ok)*V(pwm_ok)*V(a1_hi)*(1.0-V(a2_hi))
Bao2 ao2_drv 0 V=V(vm)*V(pwr)*V(stby_ok)*V(pwm_ok)*V(a2_hi)*(1.0-V(a1_hi))
Ro1 ao1_drv ao1 1.5
Ro2 ao2_drv ao2 1.5
Rmotor ao1 ao2 12
"""
    res = _run_ngspice_op(netlist, ["ao1", "ao2"])
    v_motor = res["ao1"] - res["ao2"]
    if expected_active:
        assert 9.2 < v_motor < 9.9
    else:
        assert abs(v_motor) < 0.05


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
def test_esp32_c3_supermini_ldo_outputs_3v3():
    netlist = """
* ESP32-C3 SuperMini 5V to 3V3 LDO Smoke Test
Vin n5v 0 DC 5.0
Riq5 n5v 0 200
Bvav vav 0 V=0.5*((V(n5v)-1.1)+sqrt((V(n5v)-1.1)*(V(n5v)-1.1)+0.0025))
Breg drv 0 V=0.5*(V(vav)+3.3-sqrt((V(vav)-3.3)*(V(vav)-3.3)+0.0025))*0.5*(1.0+tanh(6.0*(V(n5v)-2.0)))
Rout drv n3v3 1.0
Riq3 n3v3 0 150
"""
    res = _run_ngspice_op(netlist, ["n3v3"])
    assert 3.15 < res["n3v3"] < 3.35


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
def test_bldc_motor_star_winding_midpoint():
    netlist = """
* BLDC 3-Phase Star Winding Smoke Test
Vu u 0 DC 12
Vv v 0 DC 0
Ru u n_star 1.0
Rv v n_star 1.0
Rw w n_star 1.0
Rbleed n_star 0 1e6
"""
    res = _run_ngspice_op(netlist, ["n_star"])
    assert 5.9 < res["n_star"] < 6.1
