from mgixlab.engines.embedded.runtime import (
    McuExecutionReport,
    PinDrive,
    run_mcu_firmware,
)

DEFAULT_FIRMWARE = """void setup() {
  Serial.begin(9600);
  pinMode(13, OUTPUT);
  pinMode(9, OUTPUT);
}

void loop() {
  digitalWrite(13, HIGH);
  analogWrite(9, 128);
  Serial.println("LED ON - t=" + String(millis()) + "ms");
  delay(2);
  digitalWrite(13, LOW);
  Serial.println("LED OFF - t=" + String(millis()) + "ms");
  delay(2);
}"""


def compile_mcu_pins(
    firmware: str,
    vcc: float,
    port_ids: list[str],
    stop_time_ms: float = 20.0,
    adc_bits: int = 10,
    sense_voltages: dict[str, float] | None = None,
    sense_waveforms: dict[str, list[tuple[float, float]]] | None = None,
    peripherals: list[dict[str, Any]] | None = None,
) -> list[PinDrive]:
    return run_mcu_firmware(
        firmware=firmware,
        vcc=vcc,
        port_ids=port_ids,
        stop_time_ms=stop_time_ms,
        adc_bits=adc_bits,
        sense_voltages=sense_voltages,
        sense_waveforms=sense_waveforms,
        peripherals=peripherals,
    ).drives


__all__ = ["DEFAULT_FIRMWARE", "McuExecutionReport", "PinDrive", "compile_mcu_pins", "run_mcu_firmware"]
