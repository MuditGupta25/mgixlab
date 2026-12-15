import math
import shutil

import pytest

from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment


pytestmark = pytest.mark.skipif(
    shutil.which("ngspice") is None,
    reason="ngspice is not installed",
)


def run(experiment):
    result = NgspiceEngine().execute(
        SimulationRequest(
            experiment_id=experiment.id,
            experiment=experiment,
            analysis_type="dc_operating_point",
        )
    )
    assert result.status == "VALID", (
        result.diagnostics,
        result.raw_output,
        result.metadata.get("netlist"),
    )
    return {m.name: m.value for m in result.measurements}


def component(model_id, component_id, parameters=None):
    ports = {
        "passive.resistor": ["a", "b"],
        "passive.capacitor": ["a", "b"],
        "passive.inductor": ["a", "b"],
        "source.voltage_ideal": ["positive", "negative"],
        "source.current_ideal": ["positive", "negative"],
        "semiconductor.diode": ["anode", "cathode"],
        "reference.electrical_ground": ["gnd"],
    }[model_id]
    return {
        "id": component_id,
        "model_id": model_id,
        "parameters": parameters or {},
        "ports": [{"id": p} for p in ports],
    }


def make_experiment(components, connections):
    return Experiment(
        name="Independent DC physics test",
        components=components,
        connections=[
            {
                "id": f"W{i}",
                "endpoints": [
                    {"kind": "port", "component_id": cid, "port_id": pid}
                    for cid, pid in endpoints
                ],
            }
            for i, endpoints in enumerate(connections)
        ],
    )


def resistor_source_experiment():
    return make_experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component("reference.electrical_ground", "GND"),
        ],
        [
            [("V1", "positive"), ("R1", "a")],
            [("R1", "b"), ("V1", "negative"), ("GND", "gnd")],
        ],
    )


def test_resistor_obeys_ohms_law_and_power_balance():
    values = run(resistor_source_experiment())

    voltage = values["component_voltage:R1"]
    current = values["component_current:R1"]
    power = values["component_power:R1"]

    assert voltage == pytest.approx(5.0, abs=1e-8)
    assert current == pytest.approx(voltage / 1000, rel=1e-7)
    assert power == pytest.approx(voltage * current, rel=1e-7)
    assert power == pytest.approx(current**2 * 1000, rel=1e-7)

    source_current = values["component_current:V1"]
    source_absorbed = values["component_power:V1"]
    source_delivered = values["component_delivered_power:V1"]

    assert source_current == pytest.approx(-current, rel=1e-7)
    assert source_absorbed == pytest.approx(-power, rel=1e-7)
    assert source_delivered == pytest.approx(power, rel=1e-7)


def test_current_source_direction_and_delivered_power():
    experiment = make_experiment(
        [
            component("source.current_ideal", "I1", {"current": 0.002}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component("reference.electrical_ground", "GND"),
        ],
        [
            [("I1", "positive"), ("GND", "gnd")],
            [("I1", "negative"), ("R1", "a")],
            [("R1", "b"), ("GND", "gnd")],
        ],
    )
    values = run(experiment)

    assert values["component_current:I1"] == pytest.approx(0.002)
    assert values["component_voltage:I1"] == pytest.approx(-2.0, abs=1e-7)
    assert values["component_power:I1"] == pytest.approx(-0.004, rel=1e-6)
    assert values["component_delivered_power:I1"] == pytest.approx(0.004, rel=1e-6)
    assert values["component_current:R1"] == pytest.approx(0.002, rel=1e-6)
    assert values["component_power:R1"] == pytest.approx(0.004, rel=1e-6)


def test_capacitor_is_open_circuit_at_dc_steady_state():
    experiment = make_experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component("passive.capacitor", "C1", {"capacitance": 1e-6}),
            component("reference.electrical_ground", "GND"),
        ],
        [
            [("V1", "positive"), ("R1", "a"), ("C1", "a")],
            [("R1", "b"), ("C1", "b"), ("V1", "negative"), ("GND", "gnd")],
        ],
    )
    values = run(experiment)

    assert values["component_voltage:C1"] == pytest.approx(5.0, abs=1e-7)
    assert values["component_current:C1"] == pytest.approx(0.0, abs=1e-15)
    assert values["component_power:C1"] == pytest.approx(0.0, abs=1e-15)


def test_inductor_is_short_circuit_at_dc_steady_state():
    experiment = make_experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component("passive.inductor", "L1", {"inductance": 0.01}),
            component("reference.electrical_ground", "GND"),
        ],
        [
            [("V1", "positive"), ("R1", "a")],
            [("R1", "b"), ("L1", "a")],
            [("L1", "b"), ("V1", "negative"), ("GND", "gnd")],
        ],
    )
    values = run(experiment)

    assert values["component_voltage:L1"] == pytest.approx(0.0, abs=1e-8)
    assert values["component_current:L1"] == pytest.approx(0.005, rel=1e-6)
    assert values["component_power:L1"] == pytest.approx(0.0, abs=1e-10)


def diode_experiment(source_voltage):
    return make_experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component(
                "semiconductor.diode",
                "D1",
                {"saturation_current": 1e-14, "emission_coefficient": 1.0},
            ),
            component("reference.electrical_ground", "GND"),
        ],
        (
            [
                [("V1", "positive"), ("R1", "a")],
                [("R1", "b"), ("D1", "anode")],
                [("D1", "cathode"), ("V1", "negative"), ("GND", "gnd")],
            ]
            if source_voltage > 0
            else [
                [("V1", "positive"), ("GND", "gnd")],
                [("V1", "negative"), ("R1", "a")],
                [("R1", "b"), ("D1", "anode")],
                [("D1", "cathode"), ("GND", "gnd")],
            ]
        ),
    )


def test_diode_forward_bias_matches_shockley_equation():
    values = run(diode_experiment(5))
    voltage = values["component_voltage:D1"]
    current = values["component_current:D1"]

    assert voltage > 0
    assert current > 0

    # Independent Shockley equation at ngspice's default temperature
    # (27 degrees C), with the model's Is and emission coefficient.
    thermal_voltage = 8.617333262e-5 * 300.15
    expected_current = 1e-14 * (
        math.exp(voltage / thermal_voltage) - 1
    )
    assert current == pytest.approx(expected_current, rel=0.03)


def test_diode_reverse_bias_has_reverse_current():
    values = run(diode_experiment(-5))
    voltage = values["component_voltage:D1"]
    current = values["component_current:D1"]

    assert voltage < 0
    assert current < 0
    assert abs(current) < 1e-10
