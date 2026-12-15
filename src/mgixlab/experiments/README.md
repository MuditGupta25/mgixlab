# Experiment Schema & Breadboard Solver (`src/mgixlab/experiments/`)

Data models and physical fixture resolution for MGIXLAB circuit experiments.

## Modules

- `schema.py` — Defines `Experiment`, `ComponentInstance`, `Connection`, `Endpoint`, and `AnalysisSpec`. Preserves unknown component models and extra frontend metadata without data loss.
- `serialization.py` — JSON import/export helpers ensuring round-trip fidelity between saved files, the frontend canvas, and backend APIs.
- `breadboard.py` — Resolves 830-point solderless breadboard hole coordinates (`A1`–`J63`, top/bottom `+` and `-` power rails) into connected electrical nets.
