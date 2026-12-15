from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment


def test_cpp_loops_conditionals_and_serial_monitor():
    firmware = """
    void setup() {
      Serial.begin(9600);
      pinMode(13, OUTPUT);
    }
    void loop() {
      for (int i = 0; i < 3; i++) {
        if (i % 2 == 0) {
          digitalWrite(13, HIGH);
          Serial.println("EVEN=" + String(i));
        } else {
          digitalWrite(13, LOW);
          Serial.println("ODD=" + String(i));
        }
        delay(2);
      }
    }
    """
    exp = Experiment(
        id="cpp-loop-serial",
        name="C++ Loop & Serial",
        components=[
            {"id": "U1", "model_id": "mcu.arduino_uno", "parameters": {"logic_voltage": 5.0, "firmware": firmware}},
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d13"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(
        SimulationRequest(
            experiment_id="cpp-loop-serial",
            analysis_type="transient",
            experiment=exp,
            parameters={"stop_time": 0.006, "time_step": 0.0002, "initial_conditions": False},
        )
    )
    assert res.status == "VALID"
    telemetry = res.metadata["mcu_telemetry"]["U1"]
    assert "EVEN=0" in telemetry["serial_output"]
    assert "ODD=1" in telemetry["serial_output"]
    assert max(res.series[0].y) > 4.85
    assert min(res.series[0].y) < 0.1


def test_analog_read_potentiometer_closed_loop_feedback():
    firmware = """
    void setup() {
      Serial.begin(9600);
      pinMode(13, OUTPUT);
    }
    void loop() {
      int val = analogRead(A0);
      Serial.println("ADC=" + String(val));
      if (val > 700) {
        digitalWrite(13, HIGH);
      } else {
        digitalWrite(13, LOW);
      }
      delay(5);
    }
    """
    exp = Experiment(
        id="adc-pot",
        name="ADC Potentiometer Feedback",
        components=[
            {"id": "U1", "model_id": "mcu.arduino_uno", "parameters": {"logic_voltage": 5.0, "firmware": firmware}},
            {"id": "POT1", "model_id": "passive.potentiometer", "parameters": {"resistance": 10000.0, "position": 0.2}},
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "5v"}, {"kind": "port", "component_id": "POT1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "POT1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "POT1", "port_id": "wiper"}, {"kind": "port", "component_id": "U1", "port_id": "a0"}]},
            {"id": "W4", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d13"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W5", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W6", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(SimulationRequest(experiment_id="adc-pot", analysis_type="dc_operating_point", experiment=exp))
    assert res.status == "VALID"
    telemetry = res.metadata["mcu_telemetry"]["U1"]
    assert telemetry["pin_states"]["a0"]["adc"] > 800
    assert telemetry["pin_states"]["d13"]["logic"] == "HIGH"
    assert "ADC=" in telemetry["serial_output"]


def test_input_pullup_pushbutton_and_micropython_print():
    firmware = """
    void setup() {
      Serial.begin(9600);
      pinMode(2, INPUT_PULLUP);
      pinMode(13, OUTPUT);
    }
    void loop() {
      if (digitalRead(2) == LOW) {
        digitalWrite(13, HIGH);
        Serial.println("PRESSED");
      } else {
        digitalWrite(13, LOW);
        Serial.println("OPEN");
      }
      delay(5);
    }
    """
    exp = Experiment(
        id="btn-pullup",
        name="Button INPUT_PULLUP",
        components=[
            {"id": "U1", "model_id": "mcu.arduino_uno", "parameters": {"logic_voltage": 5.0, "firmware": firmware}},
            {"id": "SW1", "model_id": "switch.push_button_no", "initial_state": {"pressed": True}},
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d2"}, {"kind": "port", "component_id": "SW1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "SW1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d13"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W4", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W5", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(SimulationRequest(experiment_id="btn-pullup", analysis_type="dc_operating_point", experiment=exp))
    assert res.status == "VALID"
    telemetry = res.metadata["mcu_telemetry"]["U1"]
    assert "PRESSED" in telemetry["serial_output"]
    assert telemetry["pin_states"]["d13"]["logic"] == "HIGH"
