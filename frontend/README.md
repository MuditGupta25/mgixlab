# Frontend (`frontend/`)

React + Vite + TypeScript web interface for MGIXLAB, rendered inside the Tauri v2 desktop window (and runnable standalone in a browser during development).

## Directory Layout

- `src/` — Application state, interactive 2D breadboard/schematic canvas, component palette, property inspector, Serial Monitor, oscilloscope/logic probe, and Code-to-Circuit modal.
  - `src/components/` — Core workspace panels and reusable UI primitives (`src/components/ui/`).
  - `src/utils/` — Netlist serialization, pin geometry helpers, and backend API client utilities.
- `public/components/` — Static SVG/PNG component artwork and pin-anchor assets loaded onto the canvas.
- `src-tauri/` — Native Rust desktop shell and bundled Python/Ngspice sidecar binaries (see [`src-tauri/README.md`](./src-tauri/README.md)).
- `dist/` — Production Vite bundle embedded into the Tauri desktop executable at build time.

## How It Connects to the Backend

At startup, the Tauri shell injects the dynamic localhost port of `mgixlab-server`. When you click **Start Simulation** or **Resume Simulation**, the frontend serializes the active canvas into an `Experiment` JSON payload and sends `POST /api/simulate` (or stateful simulation requests) to the local FastAPI engine.

## Common Commands

    npm install        # Install frontend dependencies
    npm run dev        # Start Vite dev server on localhost
    npm run build      # Build production bundle into dist/
    npm run tauri build # Build native desktop installers (.deb, .msi, .exe, .dmg)
