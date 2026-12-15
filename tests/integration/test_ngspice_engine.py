import shutil

import pytest

from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.serialization import load_experiment


EXAMPLE = "examples/dc_resistor_grounded.json"


@pytest.mark.skipif(
    shutil.which("ngspice") is None,
    reason="ngspice is not installed",
)
def test_real_ngspice_dc_simulation():
    experiment = load_experiment(EXAMPLE)
    engine = NgspiceEngine()

    result = engine.execute(
        SimulationRequest(
            experiment_id=experiment.id,
            experiment=experiment,
            analysis_type="dc_operating_point",
        )
    )

    assert result.status == "VALID", result.raw_output
    assert result.engine_id == "ngspice"
    assert result.engine_version != "unavailable"
    assert result.raw_output
    assert result.metadata["return_code"] == 0

    values = {m.name: m.value for m in result.measurements}

    assert values["node_voltage:n1"] == pytest.approx(5.0, abs=1e-8)
    assert values["component_voltage:R1"] == pytest.approx(5.0, abs=1e-8)
    assert values["component_current:R1"] == pytest.approx(0.005, rel=1e-6)
    assert values["component_power:R1"] == pytest.approx(0.025, rel=1e-6)
    assert values["component_current:V1"] == pytest.approx(-0.005, rel=1e-6)
    assert values["component_power:V1"] == pytest.approx(-0.025, rel=1e-6)


def test_unsupported_analysis_is_reported():
    engine = NgspiceEngine()
    result = engine.execute(
        SimulationRequest(analysis_type="ac_sweep")
    )

    assert result.status == "UNSUPPORTED"
    assert result.diagnostics[0].code == "ANALYSIS_UNSUPPORTED"


def test_missing_experiment_is_invalid():
    engine = NgspiceEngine()
    result = engine.execute(
        SimulationRequest(analysis_type="dc_operating_point")
    )

    assert result.status == "INVALID_CIRCUIT"
    assert result.diagnostics[0].code == "EXPERIMENT_MISSING"


def test_missing_executable_is_reported():
    engine = NgspiceEngine(executable="/definitely/not/ngspice")
    result = engine.execute(
        SimulationRequest(
            analysis_type="dc_operating_point",
            experiment={},
        )
    )

    assert result.status == "UNSUPPORTED"
    assert result.diagnostics[0].code == "ENGINE_NOT_FOUND"
