import pytest

from mgixlab.analysis.settings import (
    normalize_analysis_settings,
    normalize_experiment_analyses,
)
from mgixlab.engines.contracts import MeasurementSeries, SimulationResult


def test_default_transient_settings():
    settings = normalize_analysis_settings("transient", {})
    assert settings["start_time"] == 0.0
    assert settings["stop_time"] == 0.1
    assert settings["time_step"] > 0


def test_transient_rejects_invalid_interval():
    with pytest.raises(ValueError):
        normalize_analysis_settings(
            "transient",
            {"start_time": 1.0, "stop_time": 1.0},
        )


def test_ac_sweep_defaults_and_validation():
    settings = normalize_analysis_settings("ac_sweep", {})
    assert settings["start_frequency"] == 1.0
    assert settings["stop_frequency"] == 1e6

    with pytest.raises(ValueError):
        normalize_analysis_settings(
            "ac_sweep",
            {"start_frequency": 1000, "stop_frequency": 10},
        )


def test_dc_sweep_requires_source():
    with pytest.raises(ValueError):
        normalize_analysis_settings("dc_sweep", {})


def test_dc_sweep_rejects_wrong_direction():
    with pytest.raises(ValueError):
        normalize_analysis_settings(
            "dc_sweep",
            {"source": "V1", "start": 5, "stop": 0, "step": 0.1},
        )


def test_experiment_analyses_default_to_dc():
    result = normalize_experiment_analyses([])
    assert result == [{"type": "dc_operating_point", "settings": {}}]


def test_experiment_analyses_normalize_transient():
    result = normalize_experiment_analyses([
        {"type": "transient", "settings": {"stop_time": 2.0}}
    ])
    assert result[0]["settings"]["stop_time"] == 2.0


def test_measurement_series_contract():
    series = MeasurementSeries(
        name="node_voltage:n1",
        unit="V",
        x_name="time",
        x_unit="s",
        x=[0.0, 0.1, 0.2],
        y=[0.0, 1.0, 0.5],
    )
    series.validate_lengths()
    assert len(series.x) == len(series.y)


def test_simulation_result_keeps_scalar_and_series_data():
    result = SimulationResult(
        status="VALID",
        analysis_type="transient",
        series=[{
            "name": "node_voltage:n1",
            "unit": "V",
            "x": [0.0, 0.1],
            "y": [0.0, 5.0],
        }],
    )
    assert len(result.series) == 1
