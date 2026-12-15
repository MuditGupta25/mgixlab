import mgixlab.api.app as _api_mod
from fastapi.testclient import TestClient

_app = _api_mod.create_app() if hasattr(_api_mod, "create_app") else _api_mod.app
client = TestClient(_app)

V_MOD, V_POS, V_NEG = 'source.voltage_ideal', 'positive', 'negative'
G_MOD, G_PORT = 'reference.electrical_ground', 'gnd'
R_MOD, R_A, R_B = 'passive.resistor', 'a', 'b'


def _port(cid: str, pid: str) -> dict:
    return {"kind": "port", "component_id": cid, "port_id": pid}


def _states(data: dict) -> dict:
    res = data["result"]
    cs = res.get("component_states") or res.get("metadata", {}).get("component_states") or {}
    return cs.get("components", cs)


def test_74hc08_and_74hc04_logic_gates():
    payload = {
        "experiment": {
            "id": "exp_logic",
            "name": "74HC08 AND + 74HC04 NOT",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "u_and", "model_id": "ic.74hc08", "parameters": {}},
                {"id": "u_not", "model_id": "ic.74hc04", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("u_and", "vcc"), _port("u_not", "vcc")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("u_and", "gnd"), _port("u_not", "gnd")]},
                # Gate 1: 1 AND 1 = 1 -> inverted = 0
                {"id": "c3", "endpoints": [_port("vcc", V_POS), _port("u_and", "a1"), _port("u_and", "b1")]},
                {"id": "c4", "endpoints": [_port("u_and", "y1"), _port("u_not", "a1")]},
                # Gate 2: 1 AND 0 = 0 -> inverted = 1
                {"id": "c5", "endpoints": [_port("vcc", V_POS), _port("u_and", "a2")]},
                {"id": "c6", "endpoints": [_port("gnd", G_PORT), _port("u_and", "b2")]},
                {"id": "c7", "endpoints": [_port("u_and", "y2"), _port("u_not", "a2")]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    st = _states(res.json())
    assert st["u_and"]["outputs"]["y1"] > 4.8
    assert st["u_and"]["outputs"]["y2"] < 0.2
    assert st["u_not"]["outputs"]["y1"] < 0.2
    assert st["u_not"]["outputs"]["y2"] > 4.8


def test_74hc138_3to8_decoder():
    # Select address CBA = 101 (5) -> Y5 LOW, all others HIGH
    payload = {
        "experiment": {
            "id": "exp_138",
            "name": "74HC138 Decoder",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "dec", "model_id": "ic.74hc138", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("dec", "vcc"), _port("dec", "g1"), _port("dec", "a"), _port("dec", "c")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("dec", "gnd"), _port("dec", "g2a"), _port("dec", "g2b"), _port("dec", "b")]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    outs = _states(res.json())["dec"]["outputs"]
    assert outs["y5"] < 0.2
    assert outs["y0"] > 4.8
    assert outs["y7"] > 4.8


def test_74ls47_bcd_to_7segment_digit_1():
    # BCD DCBA = 0001 (digit 1) -> b_seg & c_seg active LOW, a_seg & g_seg inactive HIGH
    payload = {
        "experiment": {
            "id": "exp_47",
            "name": "74LS47 Decoder",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "bcd", "model_id": "ic.74ls47", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("bcd", "vcc"), _port("bcd", "a")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("bcd", "gnd"), _port("bcd", "b"), _port("bcd", "c"), _port("bcd", "d")]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    segs = _states(res.json())["bcd"]["segments"]
    assert segs["b_seg"] < 0.2
    assert segs["c_seg"] < 0.2
    assert segs["a_seg"] > 4.8
    assert segs["g_seg"] > 4.8


def test_cd4051_analog_mux_routes_selected_channel():
    # Select CH3 (CBA = 011) carrying 3.3V -> COM = 3.3V
    payload = {
        "experiment": {
            "id": "exp_4051",
            "name": "CD4051 Mux",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "vin3", "model_id": V_MOD, "parameters": {"voltage": 3.3}},
                {"id": "mux", "model_id": "ic.cd4051", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("mux", "vcc"), _port("mux", "a"), _port("mux", "b")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("mux", "gnd"), _port("mux", "c"), _port("mux", "inh")]},
                {"id": "c3", "endpoints": [_port("vin3", V_POS), _port("mux", "ch3")]},
                {"id": "c4", "endpoints": [_port("vin3", V_NEG), _port("gnd", G_PORT)]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    com_v = _states(res.json())["mux"]["com_v"]
    assert 3.25 <= com_v <= 3.35


def test_4n35_optocoupler_and_max232_transceiver():
    payload = {
        "experiment": {
            "id": "exp_iso_rs232",
            "name": "4N35 + MAX232",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "opto", "model_id": "ic.4n35", "parameters": {}},
                {"id": "r_led", "model_id": R_MOD, "parameters": {"resistance": 330.0}},
                {"id": "r_col", "model_id": R_MOD, "parameters": {"resistance": 1000.0}},
                {"id": "rs", "model_id": "ic.max232", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("r_led", R_A), _port("r_col", R_A), _port("rs", "vcc"), _port("rs", "t1in")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("opto", "cathode"), _port("opto", "emitter"), _port("rs", "gnd")]},
                {"id": "c3", "endpoints": [_port("r_led", R_B), _port("opto", "anode")]},
                {"id": "c4", "endpoints": [_port("r_col", R_B), _port("opto", "collector")]},
                # Loop T1OUT (-9V) into R1IN -> R1OUT should invert back to +5V TTL HIGH
                {"id": "c5", "endpoints": [_port("rs", "t1out"), _port("rs", "r1in")]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    st = _states(res.json())
    assert st["opto"]["active"] is True
    assert st["opto"]["vce"] < 0.5
    assert st["rs"]["t1out_v"] < -7.0
    assert st["rs"]["r1out_v"] > 4.5


def test_pcf8574_io_expander_and_mcp3008_adc():
    payload = {
        "experiment": {
            "id": "exp_bus_ics",
            "name": "PCF8574 + MCP3008",
            "components": [
                {"id": "vcc", "model_id": V_MOD, "parameters": {"voltage": 5.0}},
                {"id": "ain", "model_id": V_MOD, "parameters": {"voltage": 4.0}},
                {"id": "ioexp", "model_id": "ic.pcf8574", "parameters": {}},
                {"id": "r_int", "model_id": R_MOD, "parameters": {"resistance": 4700.0}},
                {"id": "adc", "model_id": "ic.mcp3008", "parameters": {}},
                {"id": "gnd", "model_id": G_MOD, "parameters": {}},
            ],
            "connections": [
                {"id": "c1", "endpoints": [_port("vcc", V_POS), _port("ioexp", "vcc"), _port("r_int", R_A), _port("adc", "vdd"), _port("adc", "vref")]},
                {"id": "c2", "endpoints": [_port("vcc", V_NEG), _port("gnd", G_PORT), _port("ioexp", "gnd"), _port("ioexp", "p0"), _port("adc", "dgnd"), _port("adc", "agnd"), _port("adc", "cs")]},
                {"id": "c3", "endpoints": [_port("r_int", R_B), _port("ioexp", "int_pin")]},
                {"id": "c4", "endpoints": [_port("ain", V_POS), _port("adc", "ch0")]},
                {"id": "c5", "endpoints": [_port("ain", V_NEG), _port("gnd", G_PORT)]},
            ],
        },
        "analysis_type": "dc_operating_point",
    }
    res = client.post("/api/simulate", json=payload)
    assert res.status_code == 200, res.text
    st = _states(res.json())
    # P0 pulled to GND -> INT asserts LOW, while ungrounded P1 floats HIGH via weak pull-up
    assert st["ioexp"]["int_v"] < 0.3
    assert st["ioexp"]["ports"]["p1"] > 4.5
    assert 3.95 <= st["adc"]["ch0_v"] <= 4.05
