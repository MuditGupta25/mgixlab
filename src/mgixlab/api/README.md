# HTTP API Layer (`src/mgixlab/api/`)

FastAPI application exposing MGIXLAB's simulation and static analysis capabilities over localhost HTTP.

## Key File

- `app.py` — Initializes the global `ComponentModelRegistry` and `NgspiceEngine`, mounts `stateful_sim_router` and `auth_projects_router`, configures CORS and GZip compression, and defines core REST endpoints:
  - `GET /api/health` — Readiness probe checked by Tauri and `build_sidecar.py --self-test`.
  - `POST /api/analyze` — Runs non-destructive structural and connectivity checks on an `Experiment` payload without invoking Ngspice.
  - `POST /api/simulate` — Validates the incoming experiment, executes `dc_operating_point` or `transient` simulation via `NgspiceEngine`, and returns node voltages, branch currents, waveforms, and diagnostics.
