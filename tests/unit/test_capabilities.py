from mgixlab.experiments import Experiment
from mgixlab.analysis import analyze_experiment, create_analysis_plan
from mgixlab.models import create_builtin_registry


def resistor_experiment(parameters, analyses=None):
    return Experiment(
        components=[{
            "id": "r1",
            "model_id": "passive.resistor",
            "parameters": parameters,
        }],
        analyses=analyses or [],
    )


def test_required_resistance_is_detected():
    report = analyze_experiment(resistor_experiment({}))
    assert any(d.code == "PARAMETER_REQUIRED" for d in report.diagnostics)
    assert report.status == "INVALID_CIRCUIT"


def test_negative_resistance_is_rejected():
    report = analyze_experiment(
        resistor_experiment({"resistance": -10})
    )
    assert any(d.code == "PARAMETER_OUT_OF_RANGE" for d in report.diagnostics)


def test_non_numeric_resistance_is_rejected():
    report = analyze_experiment(
        resistor_experiment({"resistance": "one thousand"})
    )
    assert any(d.code == "PARAMETER_TYPE_INVALID" for d in report.diagnostics)


def test_zero_resistance_is_rejected():
    report = analyze_experiment(
        resistor_experiment({"resistance": 0})
    )
    assert any(d.code == "PARAMETER_OUT_OF_RANGE" for d in report.diagnostics)


def test_valid_resistance_passes_parameter_validation():
    report = analyze_experiment(
        resistor_experiment({"resistance": 1000})
    )
    assert not any(
        d.code.startswith("PARAMETER_") and d.severity == "error"
        for d in report.diagnostics
    )


def test_analysis_planner_accepts_supported_analysis():
    experiment = resistor_experiment(
        {"resistance": 1000},
        [{"type": "dc_operating_point"}],
    )
    plan = create_analysis_plan(experiment, create_builtin_registry())
    assert plan.supported
    assert plan.executable_analyses == ["dc_operating_point"]


def test_analysis_planner_rejects_unknown_analysis():
    experiment = resistor_experiment(
        {"resistance": 1000},
        [{"type": "quantum_trajectory"}],
    )
    plan = create_analysis_plan(experiment, create_builtin_registry())
    assert not plan.supported
    assert plan.executable_analyses == []
