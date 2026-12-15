# Modular Component Bundles (`src/mgixlab/components/`)

Self-contained component packages auto-discovered at startup and merged into the central `ComponentModelRegistry`.

## Structure of Each Component Package

Every component folder (e.g., `dc_supply/`, `arduino_uno/`, `timer_555/`, `l298n_module/`, `servo/`, `relay_5v/`) exports a `ComponentBundle` in `model.py` (and optional stamping/runtime logic in `behavior.py`) defining:

- `model_id` & `aliases` — Primary identifier (such as `source.dc_supply`) and backward-compatible model IDs.
- `ports` — `PortSpec` entries with canonical IDs (`positive`, `negative`, `a`, `b`) and frontend pin aliases (`1`, `2`, `vcc`, `gnd`).
- `parameters` — Default values, units, and validation constraints.
- `capabilities` & `spice_handler` — SPICE element stamping rules or behavioral IC hooks.

## Key Support Modules

- `__init__.py` — Implements `discover_component_bundles()` with multi-strategy discovery (`pkgutil.iter_modules`, filesystem scan, and PyInstaller frozen TOC lookup) so all 50+ bundles load reliably both in source mode and inside single-file desktop binaries.
- `_base.py` — Dataclasses (`ComponentBundle`, `PortSpec`) used by all component modules.
- `_mcu_common.py` — Shared pinout and firmware helpers across microcontroller board bundles.
- `_solver_bridge.py` — Normalizes legacy/frontend model IDs and expands port alias equivalence groups (`1` <-> `a`, `2` <-> `b`, datasheet pin names) during netlist compilation.
