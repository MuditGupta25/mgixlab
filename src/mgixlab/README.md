# Core Python Package (`src/mgixlab/`)

Local-first simulation engine, component registry, firmware runtime, and FastAPI server for MGIXLAB.

## Top-Level Modules

- `cli.py` — Command-line entrypoint (`mgixlab`) for launching the local server or running headless checks.
- `stateful_sim.py` — Stateful interactive simulation router managing live stepped simulations, switch/potentiometer updates, and oscilloscope waveform buffers.
- `auth_projects.py` — Local project persistence and account/workspace endpoints.

## Subpackages

| Package | Responsibility |
| :--- | :--- |
| [`api/`](./api/README.md) | FastAPI HTTP routes (`/api/health`, `/api/simulate`, static analysis) |
| [`engines/`](./engines/README.md) | Analog SPICE/Ngspice compiler & solver, embedded MCU runtime, multiphysics state |
| [`components/`](./components/README.md) | 50+ self-contained modular component bundles and port alias bridge |
| [`models/`](./models/README.md) | Versioned `ComponentModelRegistry` and canonical parameter/port schemas |
| [`analysis/`](./analysis/README.md) | Pre-simulation structural, topological, and parameter validation |
| [`experiments/`](./experiments/README.md) | Experiment JSON schema, serialization, and 830-point breadboard solver |
| [`ir/`](./ir/README.md) | Intermediate representation (IR) of electrical nodes and stamped elements |
| [`core/`](./core/README.md) | Shared domain base classes and simulator abstractions |
| [`diagnostics/`](./diagnostics/README.md) | Structured error and warning models |
| [`results/`](./results/README.md) | Standardized simulation response payloads |
