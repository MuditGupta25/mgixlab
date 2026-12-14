# MGIXLAB

**Unified Electronics, Embedded MCU, and Mechatronics Experimentation Simulator**

MGIXLAB is a local-first desktop and web simulation studio for building electronic circuits, writing Arduino C++ or MicroPython firmware, running offline Ngspice analog/transient simulations, and inspecting live oscilloscope and telemetry waveforms, making circuits two ways: Dragging components and Customized Code to circuit.

---

## Install Desktop App (`v0.1.0`)

Download the installer for your operating system from the [GitHub Releases](https://github.com/MuditGupta25/mgixlab/releases/tag/v0.1.0) page (or from the Microsoft Store on Windows):

| Platform | Installer File | Installation |
| :--- | :--- | :--- |
| **Windows (10/11 x64)** | `MGIXLAB_0.1.0_x64.msix` / `MGIXLAB_0.1.0_x64-setup.exe` / `MGIXLAB_0.1.0_x64_en-US.msi` | Install via Microsoft Store or run the `.exe` / `.msi` installer |
| **Ubuntu / Debian (x64)** | `MGIXLAB_0.1.0_amd64.deb` | `sudo apt install ./MGIXLAB_0.1.0_amd64.deb` |
| **macOS (Apple Silicon)** | `MGIXLAB_0.1.0_aarch64.dmg` | Drag **MGIXLAB** to **Applications**, then run `xattr -cr /Applications/MGIXLAB.app` |

---

## Repository Architecture

Every major directory includes its own `README.md` explaining its role and internal files:

```text
mgixlab/
├── src/mgixlab/                 # Python simulation engine, component library, & FastAPI server
│   ├── api/                     # REST endpoints (/api/simulate, /api/analyze, /api/health)
│   ├── components/              # 70+ modular electronic, sensor, actuator, & MCU bundles
│   ├── engines/                 # Analog (Ngspice), Embedded (C++/MicroPython), & Multiphysics solvers
│   ├── analysis/                # Pre-simulation topology, structural, & parameter checks
│   ├── models/                  # Canonical component definitions & alias registry
│   ├── experiments/             # Circuit experiment schema, serialization, & breadboard mapping
│   └── core/                    # Shared base classes, analog IR, diagnostics, & result models
├── frontend/                    # Vite + React + TypeScript 2D breadboard & oscilloscope UI
│   ├── src/                     # React UI components, circuit canvas, & netlist utilities
│   └── src-tauri/               # Tauri v2 native desktop shell & bundled sidecar binaries
├── tests/                       # Unit, integration, and API test suites (pytest)
├── docs/                        # Architecture notes & engineering decision records
└── examples/                    # Sample circuit & experiment definitions
````

## Quick Navigation
- Backend Core: src/mgixlab/README.md
- REST API: src/mgixlab/api/README.md
- Component Library: src/mgixlab/components/README.md
- Simulation Engines: src/mgixlab/engines/README.md
- Frontend UI: frontend/README.md & frontend/src/README.md
- Desktop Packaging (Tauri v2): frontend/src-tauri/README.md
- Testing: tests/README.md


## Core Design Principles
1. Local-First Execution: All Ngspice circuit solving and MCU firmware execution run locally on your machine with zero cloud dependency.
2. Incomplete-Safe Representation: Experiments remain valid and editable even when wires are unconnected or components are partially configured.
3. Separation of Concerns: Structural validation, component model resolution, and numerical SPICE solving are decoupled into distinct stages.
4. Actionable Diagnostics: Engine and topology errors report clear node, pin, and model diagnostics directly to the inspector UI.
