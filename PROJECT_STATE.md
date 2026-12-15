# MGIXLAB — Project State

## Product objective

Build a local-first unified electronics and mechatronics experimentation
simulator. Users must be able to represent unusual experiments even when
the current model library cannot simulate them.

## Workspace

~/project2/mgixlab

## Important boundaries

- A READY analysis report does not mean a simulation has run.
- ngspice is not yet connected to the new architecture.
- Topology extraction is currently a basic connectivity representation.
- Junction resolution and cross-domain coupling are not implemented.
- The initial registry contains only three models.

## Development policy

Local-first development. No Git/GitHub workflow required.
The old unified-simulator directory is reference-only and must remain untouched.
