import mgixlab.api.app as _api_mod
from fastapi.testclient import TestClient

_app = _api_mod.create_app() if hasattr(_api_mod, "create_app") else _api_mod.app
client = TestClient(_app)

V_MOD, V_POS, V_NEG = 'source.voltage_ideal', 'positive', 'negative'
G_MOD, G_PORT = 'reference.electrical_ground', 'gnd'
R_MOD, R_A, R_B = 'passive.resistor', 'a', 'b'
C_MOD, C_A, C_B = 'passive.capacitor', 'a', 'b'
M_MOD, M_POS, M_NEG = 'actuator.dc_motor', 'positive', 'negative'
M_PARAMS = {'resistance': 12.0, 'inductance': 0.002}


def _port(cid: str, pid: str) -> dict:
    return {"kind": "port", "component_id": cid, "port_id": pid}


def _states(data: dict) -> dict:
    res = data["result"]
    cs = res.get("component_states") or res.get("metadata", {}).get("component_states") or {}
    return cs.get("components", cs)


def test_lm7805_outputs_real_5v_under_load():
    payload = {
        "experiment": {
            "id": "exp_7805",
            "name": "LM7805 Load Test",
            "components": [
                {"id": "vin_src", "model_id": V_MOD, "parameters": {"voltage": 9.0}},
                {"id": "reg1", "model_id": "ic.lm7805", "parameters": {}},
                {"id": "r_load", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "gnd1", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vin_src", V_POS), _port("reg1", "vin")]},
                {"id": "c2", "endpoints": [_port("vin_src", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c3", "endpoints": [_port("reg1", "gnd"), _port("gnd1", G_PORT)]},
                {"id": "c4", "endpoints": [_port("reg1", "vout"), _port("r_load", R_A)]},
                {"id": "c5", "endpoints": [_port("r_load", R_B), _port("gnd1", G_PORT)]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data.get("simulation_executed") is True, data
    vstate = _states(data)["reg1"]
    assert 4.9 <= vstate["vout"] <= 5.05


def test_lm358_closed_loop_non_inverting_amplifier():
    # Gain = 1 + Rf/Rin = 1 + 1k/1k = 2.0; Vin = 1.5V -> Vout = 3.0V
    payload = {
        "experiment": {
            "id": "exp_lm358",
            "name": "LM358 Non-Inverting Amp",
            "components": [
                {"id": "vcc_src", "model_id": V_MOD, "parameters": {"voltage": 9.0}},
                {"id": "vin_src", "model_id": V_MOD, "parameters": {"voltage": 1.5}},
                {"id": "op1", "model_id": "ic.lm358", "parameters": {}},
                {"id": "rin", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "rf", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "gnd1", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc_src", V_POS), _port("op1", "vcc")]},
                {"id": "c2", "endpoints": [_port("vcc_src", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c3", "endpoints": [_port("op1", "gnd"), _port("gnd1", G_PORT)]},
                {"id": "c4", "endpoints": [_port("vin_src", V_POS), _port("op1", "in1_pos")]},
                {"id": "c5", "endpoints": [_port("vin_src", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c6", "endpoints": [_port("rin", R_A), _port("gnd1", G_PORT)]},
                {"id": "c7", "endpoints": [_port("rin", R_B), _port("op1", "in1_neg")]},
                {"id": "c8", "endpoints": [_port("rf", R_A), _port("op1", "in1_neg")]},
                {"id": "c9", "endpoints": [_port("rf", R_B), _port("op1", "out1")]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data.get("simulation_executed") is True, data
    vstate = _states(data)["op1"]
    assert 2.95 <= vstate["out1_v"] <= 3.05


def test_ne555_astable_rc_oscillator_transient():
    # Ra = 1k, Rb = 1k, C = 1uF -> f = 1.44 / (3k * 1uF) ≈ 480 Hz
    payload = {
        "experiment": {
            "id": "exp_555",
            "name": "NE555 Astable Oscillator",
            "components": [
                {"id": "vcc_src", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "t555", "model_id": "ic.ne555", "parameters": {}},
                {"id": "ra", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "rb", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "c1", "model_id": C_MOD, "parameters": {"capacitance": 1e-6}},
                {"id": "gnd1", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c_vcc", "endpoints": [_port("vcc_src", V_POS), _port("t555", "vcc")]},
                {"id": "c_gnd1", "endpoints": [_port("vcc_src", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c_gnd2", "endpoints": [_port("t555", "gnd"), _port("gnd1", G_PORT)]},
                {"id": "c_ra1", "endpoints": [_port("vcc_src", V_POS), _port("ra", R_A)]},
                {"id": "c_ra2", "endpoints": [_port("ra", R_B), _port("t555", "disch")]},
                {"id": "c_rb1", "endpoints": [_port("t555", "disch"), _port("rb", R_A)]},
                {"id": "c_rb2", "endpoints": [_port("rb", R_B), _port("t555", "thresh")]},
                {"id": "c_tt", "endpoints": [_port("t555", "thresh"), _port("t555", "trig")]},
                {"id": "c_cap1", "endpoints": [_port("t555", "trig"), _port("c1", C_A)]},
                {"id": "c_cap2", "endpoints": [_port("c1", C_B), _port("gnd1", G_PORT)]},
            ],
        },
        "analysis_type": "transient",
        "analysis_settings": {"stop_time": 0.08, "time_step": 0.0001},
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data.get("simulation_executed") is True, data
    vstate = _states(data)["t555"]
    assert 30.0 <= vstate["frequency_hz"] <= 600.0


def test_l293d_drives_dc_motor_cw():
    payload = {
        "experiment": {
            "id": "exp_l293d",
            "name": "L293D H-Bridge Motor Drive",
            "components": [
                {"id": "v_log", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "v_mot", "model_id": V_MOD, "parameters": {"voltage": 12.0}},
                {"id": "drv", "model_id": "ic.l293d", "parameters": {}},
                {"id": "mtr", "model_id": M_MOD, "parameters": M_PARAMS},
                {"id": "gnd1", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("v_log", V_POS), _port("drv", "vcc1")]},
                {"id": "c2", "endpoints": [_port("v_log", V_POS), _port("drv", "en1")]},
                {"id": "c3", "endpoints": [_port("v_log", V_POS), _port("drv", "in1")]},
                {"id": "c4", "endpoints": [_port("v_log", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c5", "endpoints": [_port("v_mot", V_POS), _port("drv", "vcc2")]},
                {"id": "c6", "endpoints": [_port("v_mot", V_NEG), _port("gnd1", G_PORT)]},
                {"id": "c7", "endpoints": [_port("drv", "gnd1"), _port("gnd1", G_PORT)]},
                {"id": "c8", "endpoints": [_port("drv", "in2"), _port("gnd1", G_PORT)]},
                {"id": "c9", "endpoints": [_port("drv", "out1"), _port("mtr", M_POS)]},
                {"id": "c10", "endpoints": [_port("drv", "out2"), _port("mtr", M_NEG)]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data.get("simulation_executed") is True, data
    vstate = _states(data)
    assert vstate["drv"]["out1_v"] > 10.0
    assert vstate["drv"]["out2_v"] < 1.0
    assert vstate["mtr"]["rpm"] > 100.0
