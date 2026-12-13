"""Reusable settings and validation for electrical analyses.

All settings are expressed in SI units unless explicitly documented.
This module is intentionally independent of any particular component.
"""

from __future__ import annotations

import math
from typing import Any


SUPPORTED_ANALYSES = {
    "dc_operating_point",
    "transient",
    "ac_sweep",
    "dc_sweep",
}


DEFAULT_SETTINGS: dict[str, dict[str, Any]] = {
    "dc_operating_point": {},
    "transient": {
        "start_time": 0.0,
        "stop_time": 0.1,
        "time_step": 1e-4,
        "max_time_step": 1e-4,
        "initial_conditions": True,
    },
    "ac_sweep": {
        "sweep_type": "decade",
        "points_per_decade": 20,
        "start_frequency": 1.0,
        "stop_frequency": 1e6,
    },
    "dc_sweep": {
        "source": None,
        "start": 0.0,
        "stop": 5.0,
        "step": 0.1,
    },
}


def _finite_number(settings: dict, key: str, default: float) -> float:
    value = settings.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Analysis setting '{key}' must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"Analysis setting '{key}' must be finite.")
    return value


def normalize_analysis_settings(
    analysis_type: str,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Apply defaults and validate one analysis configuration."""
    if analysis_type not in SUPPORTED_ANALYSES:
        raise ValueError(f"Unsupported analysis type '{analysis_type}'.")

    supplied = dict(settings or {})
    normalized = {**DEFAULT_SETTINGS[analysis_type], **supplied}

    if analysis_type == "dc_operating_point":
        return normalized

    if analysis_type == "transient":
        start = _finite_number(normalized, "start_time", 0.0)
        stop = _finite_number(normalized, "stop_time", 0.1)
        step = _finite_number(normalized, "time_step", 1e-4)
        maximum = _finite_number(normalized, "max_time_step", step)

        if start < 0:
            raise ValueError("Transient start_time cannot be negative.")
        if stop <= start:
            raise ValueError("Transient stop_time must exceed start_time.")
        if step <= 0 or maximum <= 0:
            raise ValueError("Transient time steps must be positive.")
        if maximum > stop - start:
            raise ValueError("max_time_step cannot exceed the simulation interval.")

        normalized.update({
            "start_time": start,
            "stop_time": stop,
            "time_step": step,
            "max_time_step": maximum,
            "initial_conditions": bool(normalized.get("initial_conditions", True)),
        })

    elif analysis_type == "ac_sweep":
        sweep_type = normalized.get("sweep_type")
        if sweep_type not in {"decade", "octave", "linear"}:
            raise ValueError("AC sweep_type must be decade, octave, or linear.")

        points = normalized.get("points_per_decade", 20)
        if isinstance(points, bool) or not isinstance(points, int) or points < 1:
            raise ValueError("AC points_per_decade must be a positive integer.")

        start = _finite_number(normalized, "start_frequency", 1.0)
        stop = _finite_number(normalized, "stop_frequency", 1e6)
        if start <= 0 or stop <= start:
            raise ValueError("AC frequencies must satisfy 0 < start < stop.")

        normalized.update({
            "points_per_decade": points,
            "start_frequency": start,
            "stop_frequency": stop,
        })

    elif analysis_type == "dc_sweep":
        source = normalized.get("source")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("DC sweep requires a source instance identifier.")

        start = _finite_number(normalized, "start", 0.0)
        stop = _finite_number(normalized, "stop", 5.0)
        step = _finite_number(normalized, "step", 0.1)

        if step == 0 or (stop - start) * step < 0:
            raise ValueError("DC sweep step must be nonzero and point toward stop.")
        if start == stop:
            raise ValueError("DC sweep start and stop must differ.")

        count = abs((stop - start) / step)
        if count > 1_000_000:
            raise ValueError("DC sweep would generate too many points.")

        normalized.update({"start": start, "stop": stop, "step": step})

    return normalized


def normalize_experiment_analyses(analyses: list[Any]) -> list[dict[str, Any]]:
    """Normalize all analysis requests in an experiment."""
    if not analyses:
        return [{
            "type": "dc_operating_point",
            "settings": {},
        }]

    result = []
    seen = set()

    for item in analyses:
        if hasattr(item, "model_dump"):
            item = item.model_dump()

        if not isinstance(item, dict):
            raise ValueError("Each analysis request must be an object.")

        analysis_type = item.get("type")
        if not isinstance(analysis_type, str):
            raise ValueError("Every analysis request requires a string type.")

        if analysis_type in seen:
            raise ValueError(f"Analysis '{analysis_type}' was requested more than once.")
        seen.add(analysis_type)

        settings = item.get("settings", {})
        if not isinstance(settings, dict):
            raise ValueError(f"Settings for '{analysis_type}' must be an object.")

        result.append({
            "type": analysis_type,
            "settings": normalize_analysis_settings(analysis_type, settings),
        })

    return result
