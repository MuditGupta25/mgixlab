# Pre-Simulation Analysis (`src/mgixlab/analysis/`)

Static validation and execution planning performed before running numerical solvers.

## Modules

- `structural.py` — Top-level `analyze_experiment()` entry point combining model lookup, parameter checks, and topology diagnostics.
- `topology.py` — Builds electrical connectivity graphs, detects floating nodes, missing ground references, or short-circuited voltage sources.
- `parameters.py` — Validates component parameter types and numeric bounds (e.g., positive resistance/capacitance) against model constraints.
- `settings.py` — Normalizes simulation settings (`stop_time`, time step, analysis type).
- `planning.py` — Determines which simulation domains (analog SPICE, embedded MCU, multiphysics) are required for a given experiment.
