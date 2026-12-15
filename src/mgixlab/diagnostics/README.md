# Diagnostics (`src/mgixlab/diagnostics/`)

Structured diagnostic reporting that explains circuit errors, unsupported models, and numerical convergence issues clearly to the user.

## Module

- `models.py` — Defines `Diagnostic` entries (`severity`, `code`, `message`, `component_id`, `port_id`, and remediation hints) attached to both static analysis reports and simulation responses.
