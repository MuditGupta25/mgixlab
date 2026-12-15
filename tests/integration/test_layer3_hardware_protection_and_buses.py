from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment


def test_gpio_40ma_overcurrent_detected_when_led_wired_without_resistor():
    firmware = """
    void setup() {
      pinMode(13, OUTPUT);
    }
    void loop() {
      digitalWrite(13, HIGH);
      delay(5);
    }
    """
    exp = Experiment(
        id="gpio-overcurrent",
        name="LED Without Resistor",
        components=[
            {"id": "U1", "model_id": "mcu.arduino_uno", "parameters": {"logic_voltage": 5.0, "firmware": firmware}},
            {"id": "D1", "model_id": "semiconductor.led"},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d13"}, {"kind": "port", "component_id": "D1", "port_id": "anode"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "D1", "port_id": "cathode"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(SimulationRequest(experiment_id="gpio-overcurrent", analysis_type="dc_operating_point", experiment=exp))
    assert res.status == "VALID"
    alert_codes = [a["code"] for a in res.metadata["mcu_telemetry"]["U1"]["electrical_alerts"]]
    assert "GPIO_OVERCURRENT" in alert_codes
    assert any(d.code == "GPIO_OVERCURRENT" for d in res.diagnostics)


def test_esp32_3v3_overvoltage_detected_when_exposed_to_5v_source():
    firmware = """
    void setup() {
      pinMode(2, INPUT);
    }
    void loop() {
      int x = digitalRead(2);
      delay(5);
    }
    """
    exp = Experiment(
        id="esp32-overvoltage",
        name="5V Into 3.3V ESP32 Pin",
        components=[
            {"id": "U1", "model_id": "mcu.esp32", "parameters": {"logic_voltage": 3.3, "firmware": firmware}},
            {"id": "V5", "model_id": "source.voltage_ideal", "parameters": {"voltage": 5.0}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "V5", "port_id": "positive"}, {"kind": "port", "component_id": "U1", "port_id": "gpio2"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "V5", "port_id": "negative"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(SimulationRequest(experiment_id="esp32-overvoltage", analysis_type="dc_operating_point", experiment=exp))
    assert res.status == "VALID"
    alert_codes = [a["code"] for a in res.metadata["mcu_telemetry"]["U1"]["electrical_alerts"]]
    assert "GPIO_OVERVOLTAGE" in alert_codes


def test_servo_library_and_i2c_spi_peripherals():
    firmware = """
    #include <Servo.h>
    #include <Wire.h>
    #include <SPI.h>

    Servo arm;

    void setup() {
      Serial.begin(9600);
      arm.attach(9);
      arm.write(135);

      Wire.begin();
      Wire.beginTransmission(0x68);
      Wire.write(0x75);
      Wire.endTransmission();
      Wire.requestFrom(0x68, 1);
      int who = Wire.read();

      Wire.beginTransmission(0x3C);
      Wire.write("IMU READY");
      Wire.endTransmission();

      SPI.begin();
      int rx = SPI.transfer(0x42);
      Serial.println("WHO=" + String(who) + " SPI=" + String(rx));
    }

    void loop() {
      delay(20);
    }
    """
    exp = Experiment(
        id="servo-i2c-spi",
        name="Servo + I2C + SPI",
        components=[
            {"id": "U1", "model_id": "mcu.arduino_uno", "parameters": {"logic_voltage": 5.0, "firmware": firmware}},
            {"id": "SRV1", "model_id": "actuator.servo_motor"},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "d9"}, {"kind": "port", "component_id": "SRV1", "port_id": "signal"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "SRV1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "U1", "port_id": "gnd"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    res = NgspiceEngine().execute(
        SimulationRequest(
            experiment_id="servo-i2c-spi",
            analysis_type="transient",
            experiment=exp,
            parameters={"stop_time": 0.04, "time_step": 0.0001, "initial_conditions": False},
        )
    )
    assert res.status == "VALID"
    telemetry = res.metadata["mcu_telemetry"]["U1"]
    assert telemetry["servos"][0]["angle"] == 135
    assert "WHO=104" in telemetry["serial_output"]
    assert len(telemetry["i2c_transactions"]) >= 3
    assert len(telemetry["spi_transactions"]) == 1
    assert "IMU READY" in telemetry["virtual_displays"]["oled"]["lines"]
    servo_state = res.metadata["component_states"]["components"]["SRV1"]
    assert 130 <= servo_state["angle"] <= 140
