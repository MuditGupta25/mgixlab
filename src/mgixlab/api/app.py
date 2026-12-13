from __future__ import annotations

import sys
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from mgixlab.stateful_sim import router as stateful_sim_router
from mgixlab.auth_projects import router as auth_projects_router, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import ValidationError

from mgixlab.analysis.structural import analyze_experiment
from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment
from mgixlab.models.registry import create_builtin_registry


registry = create_builtin_registry()
engine = NgspiceEngine()

app = FastAPI(
    title="MGIXLAB API",
    description="Local-first unified electronics and mechatronics simulator",
    version="0.1.0",
)
app.include_router(stateful_sim_router)

app.include_router(auth_projects_router)


app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=86400,
)


def parse_experiment(payload: dict[str, Any]) -> Experiment:
    try:
        return Experiment.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_url=False),
        ) from exc


def json_model(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [json_model(item) for item in value]
    if isinstance(value, dict):
        return {key: json_model(item) for key, item in value.items()}
    return value


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "application": "MGIXLAB",
        "engine": engine.engine_id,
        "engine_version": engine.engine_version,
    }


@app.get("/api/models")
def list_models():
    return {
        "count": len(registry),
        "models": [json_model(model) for model in registry.all()],
    }


@app.get("/api/examples/dc-resistor")
def get_dc_example():
    path = (Path(sys._MEIPASS) if getattr(sys, "_MEIPASS", None) else Path(__file__).resolve().parents[3]) / "examples" / "dc_resistor_grounded.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Example experiment not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/experiments/inspect")
def inspect_experiment(payload: dict[str, Any]):
    experiment = parse_experiment(payload)
    report = analyze_experiment(experiment, registry)

    return {
        "experiment_id": experiment.id,
        "experiment_name": experiment.name,
        "component_count": len(experiment.components),
        "connection_count": len(experiment.connections),
        "analysis": json_model(report),
        "simulation_executed": False,
    }


_STATIC_ANALYSIS_CACHE: dict[str, tuple[Any, Any]] = {}


@app.post("/api/simulate")
def simulate(payload: dict[str, Any]):
    experiment_payload = payload.get("experiment")
    analysis_type = payload.get("analysis_type", "dc_operating_point")

    if not isinstance(experiment_payload, dict):
        raise HTTPException(
            status_code=422,
            detail="'experiment' must be a JSON object.",
        )

    if not isinstance(analysis_type, str) or not analysis_type.strip():
        raise HTTPException(
            status_code=422,
            detail="'analysis_type' must be a non-empty string.",
        )

    cache_sig = payload.get("_structural_sig")
    cached = _STATIC_ANALYSIS_CACHE.get(cache_sig) if isinstance(cache_sig, str) and cache_sig else None
    if cached is not None and len(cached) == 3:
        base_exp, report, report_data = cached
        param_by_id = {
            str(c.get("id")): (c.get("parameters") or {})
            for c in (experiment_payload.get("components") or [])
            if isinstance(c, dict) and c.get("id") is not None
        }
        updated_comps = [
            comp.model_copy(update={"parameters": dict(param_by_id[comp.id])})
            if comp.id in param_by_id and comp.parameters != param_by_id[comp.id]
            else comp
            for comp in base_exp.components
        ]
        experiment = base_exp.model_copy(
            update={
                "id": str(experiment_payload.get("id") or base_exp.id),
                "components": updated_comps,
                "initial_node_voltages": dict(experiment_payload.get("initial_node_voltages") or {}),
            }
        )
    else:
        experiment = parse_experiment(experiment_payload)
        report = analyze_experiment(experiment, registry)
        report_data = json_model(report)
        if isinstance(cache_sig, str) and cache_sig:
            if len(_STATIC_ANALYSIS_CACHE) > 32:
                _STATIC_ANALYSIS_CACHE.clear()
            _STATIC_ANALYSIS_CACHE[cache_sig] = (experiment, report, report_data)

    if getattr(report, "status", None) == "INVALID_CIRCUIT":
        return {
            "status": "INVALID_CIRCUIT",
            "analysis": report_data,
            "simulation_executed": False,
            "measurements": [],
        }

    analysis_settings = payload.get("analysis_settings") or {}
    request = SimulationRequest(
        experiment_id=experiment.id,
        analysis_type=analysis_type,
        experiment=experiment,
        parameters=analysis_settings if isinstance(analysis_settings, dict) else {},
    )

    result = engine.execute(request)
    return {
        "status": result.status,
        "analysis": report_data,
        "simulation_executed": True,
        "result": json_model(result),
    }


from fastapi.responses import FileResponse

FRONTEND_DIST = (Path(sys._MEIPASS) if getattr(sys, "_MEIPASS", None) else Path(__file__).resolve().parents[3]) / "frontend" / "dist"


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API route not found.")
    if FRONTEND_DIST.is_dir():
        rel = full_path.lstrip("/")
        if rel:
            candidate = (FRONTEND_DIST / rel).resolve()
            if FRONTEND_DIST.resolve() in candidate.parents and candidate.is_file():
                headers = {"Cache-Control": "public, max-age=86400"} if rel.startswith(("assets/", "components/")) else {"Cache-Control": "no-cache"}
                return FileResponse(candidate, headers=headers)
        index_file = FRONTEND_DIST / "index.html"
        if index_file.is_file():
            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
    raise HTTPException(status_code=404, detail="Frontend build not found.")
