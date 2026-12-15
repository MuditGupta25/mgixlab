import pytest

from mgixlab.experiments import Experiment
from mgixlab.engines.analog import (
    compile_analog_ir,
    generate_spice_netlist,
)


def valid_circuit():
    return Experiment(
        id="dc-test",
        components=[
            {
                "id": "V1",
                "model_id": "source.voltage_ideal",
                "parameters": {"voltage": 5},
            },
            {
                "id": "R1",
                "model_id": "passive.resistor",
                "parameters": {"resistance": 1000},
            },
            {
                "id": "GND",
                "model_id": "reference.electrical_ground",
            },
        ],
        connections=[
            {
                "id": "c1",
                "endpoints": [
                    {"kind": "port", "component_id": "V1",
                     "port_id": "positive"},
                    {"kind": "port", "component_id": "R1",
                     "port_id": "a"},
                ],
            },
            {
                "id": "c2",
                "endpoints": [
                    {"kind": "port", "component_id": "V1",
                     "port_id": "negative"},
                    {"kind": "port", "component_id": "GND",
                     "port_id": "gnd"},
                ],
            },
            {
                "id": "c3",
                "endpoints": [
                    {"kind": "port", "component_id": "R1",
                     "port_id": "b"},
                    {"kind": "port", "component_id": "GND",
                     "port_id": "gnd"},
                ],
            },
        ],
        analyses=[{"type": "dc_operating_point"}],
    )


def test_compile_dc_circuit():
    ir = compile_analog_ir(valid_circuit())
    assert len(ir.elements) == 2
    assert ir.reference_node == "0"


def test_resistor_mapping():
    ir = compile_analog_ir(valid_circuit())
    resistor = next(e for e in ir.elements if e.element_type == "R")
    assert resistor.parameters["resistance"] == 1000


def test_voltage_source_mapping():
    ir = compile_analog_ir(valid_circuit())
    source = next(e for e in ir.elements if e.element_type == "V")
    assert source.parameters["voltage"] == 5


def test_generate_spice_netlist():
    ir = compile_analog_ir(valid_circuit())
    netlist = generate_spice_netlist(ir)
    assert "R R1" not in netlist
    assert "R1 " in netlist
    assert "V1 " in netlist
    assert ".control" in netlist
    assert "op" in netlist


def test_unknown_component_is_not_compilable():
    experiment = Experiment(components=[
        {"id": "X1", "model_id": "future.unknown"}
    ])
    with pytest.raises(ValueError, match="Unsupported component"):
        compile_analog_ir(experiment)


def test_incomplete_connection_is_not_compilable():
    experiment = valid_circuit()
    experiment.connections[0].endpoints = experiment.connections[0].endpoints[:1]
    with pytest.raises(ValueError, match="Incomplete connection"):
        compile_analog_ir(experiment)


def test_missing_ground_is_not_compilable():
    experiment = valid_circuit()
    experiment.components = [
        c for c in experiment.components if c.id != "GND"
    ]
    experiment.connections = experiment.connections[:1]
    with pytest.raises(ValueError, match="No electrical reference"):
        compile_analog_ir(experiment)


def test_same_node_terminals_are_rejected():
    experiment = valid_circuit()
    experiment.connections.append({
        "id": "short",
        "endpoints": [
            {"kind": "port", "component_id": "R1", "port_id": "a"},
            {"kind": "port", "component_id": "R1", "port_id": "b"},
        ],
    })
    with pytest.raises(ValueError, match="same node"):
        compile_analog_ir(experiment)


def test_unknown_model_blocks_analysis_plan():
    from mgixlab.analysis import create_analysis_plan
    from mgixlab.models import create_builtin_registry

    experiment = Experiment(
        components=[{"id": "X1", "model_id": "future.unknown"}],
        analyses=[{"type": "dc_operating_point"}],
    )
    plan = create_analysis_plan(experiment, create_builtin_registry())
    assert not plan.supported
    assert not plan.executable_analyses


def test_spice_names_do_not_get_duplicate_prefixes():
    ir = compile_analog_ir(valid_circuit())
    netlist = generate_spice_netlist(ir)

    assert "\nV1 " in netlist
    assert "\nR1 " in netlist
    assert "\nVV1 " not in netlist
    assert "\nRR1 " not in netlist


def test_netlist_rejects_non_finite_values():
    ir = compile_analog_ir(valid_circuit())
    resistor = next(e for e in ir.elements if e.element_type == "R")
    resistor.parameters["resistance"] = float("inf")

    with pytest.raises(ValueError, match="Invalid numeric"):
        generate_spice_netlist(ir)


def test_netlist_rejects_duplicate_element_names():
    ir = compile_analog_ir(valid_circuit())
    ir.elements[1].instance_id = ir.elements[0].instance_id

    with pytest.raises(ValueError, match="Duplicate SPICE"):
        generate_spice_netlist(ir)
