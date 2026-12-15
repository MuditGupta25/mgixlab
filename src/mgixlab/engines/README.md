# Simulation Engines (`src/mgixlab/engines/`)

Multi-domain execution backends that compile experiments into mathematical models, run solvers/firmware, and return physical telemetry.

## Subdirectories & Modules

- `base.py` & `contracts.py` — Engine base interface and `SimulationRequest` / execution contract definitions.
- `analog/` — Analog and mixed-signal SPICE pipeline:
  - `compiler.py` — Resolves component models and port aliases, runs MCU firmware first to determine driven pin voltages/waveforms, merges nets via Union-Find, and lowers components into Analog IR.
  - `ic_models.py` — Behavioral electrical macromodels for op-amps, comparators, regulators, 555 timers, 74HCxx logic gates, shift registers, counters, H-bridges, and sensors.
  - `netlist.py` — Emits valid Ngspice `.cir` netlists from Analog IR.
  - `ngspice.py` — Invokes the bundled native `ngspice` binary/library, parses operating-point and transient output tables, and builds structured results.
- `embedded/` — Microcontroller runtime:
  - `runtime.py` & `firmware.py` — Executes firmware over simulated time windows and records GPIO, PWM, ADC, and Serial output events.
  - `cpp_interpreter.py` — Interprets Arduino C++ (`setup()`, `loop()`, `pinMode`, `digitalWrite`, `analogRead`, `Serial`, `Servo`, etc.).
  - `mpy_interpreter.py` — Interprets MicroPython scripts (`machine.Pin`, `PWM`, `ADC`, `time.sleep_ms`, etc.) for boards like Raspberry Pi Pico and ESP32.
- `multiphysics/` — Electromechanical coupling:
  - `visual_state.py` — Computes mechanical motion, motor RPM, servo angles, LED brightness, and LCD/OLED display state from electrical node results.
