# Automated Test Suite (`tests/`)

Comprehensive `pytest` suite covering unit logic, analog SPICE physics, microcontroller firmware execution, and FastAPI endpoints.

## Directory Layout

- `unit/` — Fast isolated tests for experiment schemas, parameter constraints, analysis planning, component registry expansion, and the analog compiler.
- `integration/` — End-to-end physics and firmware verification:
  - `test_ngspice_engine.py` & `test_transient_engine.py` — DC operating point and transient waveform accuracy against Ngspice.
  - `test_dc_element_physics.py` & `test_new_electrical_components.py` — Passive, semiconductor, sensor, and actuator electrical behavior.
  - `test_breadboard.py` — 830-point breadboard rail and terminal-strip continuity.
  - `test_mcu_layer1_runtime.py` & `test_microcontrollers.py` — Arduino C++ and MicroPython GPIO/PWM/ADC execution.
  - `test_layer3_hardware_protection_and_buses.py` — Bus protocols and circuit protection checks.
- `test_layer1_active_ics.py` & `test_layer2_digital_and_interface_ics.py` — Op-amps, 555 timers, 74HCxx logic gates, multiplexers, and driver ICs.
- `api/` — FastAPI HTTP contract tests (`test_api.py`).

## Running Tests

    pytest                  # Run full test suite
    pytest tests/unit       # Run unit tests only
    pytest tests/api        # Run HTTP API tests
