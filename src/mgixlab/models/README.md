# Component Model Registry (`src/mgixlab/models/`)

Canonical catalog of all built-in and modular component models supported by MGIXLAB.

## Files

- `definitions.py` — Core Pydantic/dataclass definitions (`ComponentModelDefinition`, `PortDefinition`, `ParameterDefinition`) describing ports, units, constraints, supported analyses, and engine capabilities.
- `registry.py` — Implements `ComponentModelRegistry` (version-aware lookup and model ID alias resolution) and `create_builtin_registry()`, which registers:
  - Ideal SPICE passives, sources, diodes, LEDs, BJTs, MOSFETs, op-amps, switches, and 830-point breadboards.
  - Microcontroller boards (Arduino Uno, Mega 2560, Nano, ESP32, ESP8266, ESP32-S3, STM32 BluePill, Raspberry Pi Pico).
  - Behavioral ICs, sensors, displays, actuators, and mechanical/robotics elements.
  - All modular bundles discovered from `mgixlab.components`.
