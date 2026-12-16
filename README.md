# MGIXLAB

**Unified Electronics, Embedded Systems, and Mechatronics Experimentation Simulator**

MGIXLAB is a local-first, offline desktop studio for building electronic circuits, writing microcontroller firmware, running real SPICE/Ngspice analog simulations, and inspecting live waveforms on a unified 2D canvas. The app version for linux, windows, macOS is available in releases. The app is completely safe to download and open.

---

## Key Features

- **Unified Analog, Digital & Mechatronic Simulation:** Powered by a Modified Nodal Analysis (MNA) compiler and native **Ngspice** solver (`dc_operating_point` and `transient` analyses).
- **Multi-MCU Firmware Runtime:** Write and execute Arduino C++ and MicroPython firmware directly on simulated boards including Arduino Uno, Mega 2560, Nano, ESP32, ESP8266, ESP32-S3, STM32 BluePill, and Raspberry Pi Pico.
- **150+ Interactive Components:** Passive elements, semiconductors, op-amps, 555 timers, 74HCxx logic ICs, LCD/OLED/NeoPixel displays, sensors, relays, DC/stepper/servo motors, and 830-point solderless breadboards.
- **Code-to-Circuit & Virtual HIL Testbench:** Generate wired schematics from specifications and validate hardware-in-the-loop behavior offline.
- **Live Telemetry & Instruments:** Real-time Serial Monitor, interactive switches/potentiometers, and a dual-channel Oscilloscope & Logic Probe.

---

## Desktop Installation

Pre-built offline installers for Windows, Linux, and macOS are published on the [GitHub Releases](https://github.com/MuditGupta25/mgixlab/releases) page (and on the Microsoft Store for Windows):

| Platform | Package | Installation Command / Notes |
| :--- | :--- | :--- |
| **Windows 10/11** | `.msix` / `.msi` / `.exe` | Install via Microsoft Store or run `MGIXLAB_0.1.0_x64-setup.exe` |
| **Ubuntu / Debian** | `.deb` | `sudo apt install ./MGIXLAB_0.1.0_amd64.deb` |
| **macOS (Apple Silicon)** | `.dmg` | Drag `MGIXLAB.app` to Applications, then run `xattr -cr /Applications/MGIXLAB.app` |

---

## Repository Architecture

Each major directory contains its own `README.md` explaining its internal modules and data flow:

| Directory | Purpose |
| :--- | :--- |
| [`frontend/`](./frontend/README.md) | React 19 + Vite + TypeScript web UI (2D breadboard canvas, component library, oscilloscope, Code-to-Circuit) |
| [`frontend/src-tauri/`](./frontend/src-tauri/README.md) | Tauri v2 native desktop shell, Rust window/IPC bootstrap, and bundled sidecar binaries |
| [`src/mgixlab/`](./src/mgixlab/README.md) | Core Python 3.12+ simulation package, CLI, project auth, and stateful simulation session manager |
| [`src/mgixlab/api/`](./src/mgixlab/api/README.md) | FastAPI HTTP server (`/api/health`, `/api/simulate`, static structural analysis) |
| [`src/mgixlab/engines/`](./src/mgixlab/engines/README.md) | Analog SPICE/Ngspice compiler & solver, embedded MCU C++/MicroPython runtime, and multiphysics engines |
| [`src/mgixlab/components/`](./src/mgixlab/components/README.md) | Modular component bundles (50+ self-contained component definitions, behaviors, and port aliases) |
| [`src/mgixlab/models/`](./src/mgixlab/models/README.md) | Canonical versioned `ComponentModelRegistry` and schema definitions |
| [`src/mgixlab/analysis/`](./src/mgixlab/analysis/README.md) | Pre-simulation structural validation, topology union-find, parameter validation, and analysis planning |
| [`src/mgixlab/experiments/`](./src/mgixlab/experiments/README.md) | Experiment JSON schema, serialization, and 830-point breadboard hole-connectivity solver |
| [`src/mgixlab/ir/`](./src/mgixlab/ir/README.md) | Analog intermediate representation (IR) elements compiled from high-level schematics |
| [`src/mgixlab/core/`](./src/mgixlab/core/README.md) | Base domain abstractions and shared engine interfaces |
| [`src/mgixlab/diagnostics/`](./src/mgixlab/diagnostics/README.md) | Structured error, warning, and solvability diagnostic models |
| [`src/mgixlab/results/`](./src/mgixlab/results/README.md) | Standardized simulation output structures (node voltages, branch currents, waveforms, MCU telemetry) |
| [`tests/`](./tests/README.md) | Unit, integration, and API test suite (`pytest`) |

---

## Core Engineering Principles

1. **Representable Experiments:** Experiments remain valid and inspectable even when incomplete or containing unsupported components.
2. **Data Preservation:** Unknown component models and custom metadata are preserved without loss during serialization.
3. **Separation of Concerns:** Structural validation, physical compatibility, model support, and numerical solvability are evaluated independently.
4. **Authentic Execution:** All simulation waveforms and telemetry come from actual solver and firmware execution.
5. **Actionable Diagnostics:** Engine limitations and circuit errors surface clear, structured diagnostics.
6. **Pluggable Engines:** Simulation backends remain modular and extensible across analog, digital, embedded, and mechanical domains.

---

## Local Development & Building

### 1. Backend & Test Suite (Python 3.12+)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

### 2. Frontend Development Server
```bash
cd frontend
npm install
npm run dev
```

### 3. Build Standalone Sidecar & Desktop App
```bash
python3 build_sidecar.py --self-test
cd frontend && npm run tauri build
```

---

## Privacy & Copyright

- **Privacy Policy:** MGIXLAB runs completely offline and does not collect or transmit personal user data. See [`PRIVACY.md`](./PRIVACY.md).
- **Author:** Mudit Gupta (`muditgupta2518@gmail.com`) — © 2026 Mudit Gupta.
