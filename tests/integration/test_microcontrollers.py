from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment


def test_arduino_uno_digital_write_drives_external_resistor():
    experiment = Experiment(
        id="uno-led",
        name="Arduino Blink Circuit",
        components=[
            {
                "id": "U1",
                "model_id": "mcu.arduino_uno",
                "parameters": {
                    "logic_voltage": 5.0,
                    "firmware": "void setup() { pinMode(13, OUTPUT); } void loop() { digitalWrite(13, HIGH); }",
                },
            },
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d13"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    engine = NgspiceEngine()
    result = engine.execute(SimulationRequest(experiment_id="uno-led", analysis_type="dc_operating_point", experiment=experiment))
    assert result.status == "VALID"
    voltages = {m.name: m.value for m in result.measurements}
    assert any(abs(v - 5.0) < 1e-3 for v in voltages.values())


def test_esp32_pwm_transient_waveform():
    experiment = Experiment(
        id="esp32-pwm",
        name="ESP32 PWM Test",
        components=[
            {
                "id": "U1",
                "model_id": "mcu.esp32",
                "parameters": {
                    "logic_voltage": 3.3,
                    "firmware": "void setup() { pinMode(2, OUTPUT); } void loop() { analogWrite(2, 128); }",
                },
            },
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gpio2"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    engine = NgspiceEngine()
    result = engine.execute(
        SimulationRequest(
            experiment_id="esp32-pwm",
            analysis_type="transient",
            experiment=experiment,
            parameters={"time_step": 0.0001, "stop_time": 0.005, "initial_conditions": False},
        )
    )
    assert result.status == "VALID"
    assert len(result.series) >= 1
    assert max(result.series[0].y) > 3.15
    assert min(result.series[0].y) < 0.1
