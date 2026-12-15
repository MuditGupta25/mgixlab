import pytest

from mgixlab.experiments.schema import (
    ComponentInstance,
    Connection,
    Endpoint,
    Experiment,
)
from mgixlab.experiments.breadboard import (
    all_breadboard_holes,
    breadboard_hole_group,
)
from mgixlab.engines.analog.compiler import compile_analog_ir
from mgixlab.analysis.structural import analyze_experiment


def component(model_id, component_id, parameters=None):
    return ComponentInstance(
        id=component_id,
        model_id=model_id,
        parameters=parameters or {},
    )


def port(component_id, port_id):
    return Endpoint(
        kind="port",
        component_id=component_id,
        port_id=port_id,
    )


def hole(board_id, hole_id):
    return Endpoint(
        kind="breadboard_hole",
        breadboard_id=board_id,
        hole_id=hole_id,
    )


def wire(connection_id, *endpoints):
    return Connection(id=connection_id, endpoints=list(endpoints))


def breadboard_circuit(source_hole, load_hole, second_board=False):
    components = [
        component("source.voltage_ideal", "V1", {"voltage": 5}),
        component("passive.resistor", "R1", {"resistance": 1000}),
        component("physical.breadboard_830", "BB1"),
        component("reference.electrical_ground", "GND"),
    ]

    if second_board:
        components.append(
            component("physical.breadboard_830", "BB2")
        )
        load_board = "BB2"
    else:
        load_board = "BB1"

    connections = [
        wire("C1", port("V1", "positive"), hole("BB1", source_hole)),
        wire("C2", hole(load_board, load_hole), port("R1", "a")),
        wire("C3", port("R1", "b"), port("GND", "gnd")),
        wire("C4", port("V1", "negative"), port("GND", "gnd")),
    ]

    return Experiment(
        name="Breadboard circuit",
        components=components,
        connections=connections,
    )


def test_breadboard_has_exactly_830_unique_holes():
    holes = all_breadboard_holes()
    assert len(holes) == 830
    assert len(set(holes)) == 830


@pytest.mark.parametrize(
    "first,second",
    [
        ("A1", "B1"),
        ("A1", "C1"),
        ("A1", "D1"),
        ("A1", "E1"),
        ("F1", "G1"),
        ("F1", "J1"),
        ("A63", "E63"),
    ],
)
def test_terminal_strip_holes_are_connected(first, second):
    assert breadboard_hole_group(first) == breadboard_hole_group(second)


@pytest.mark.parametrize(
    "first,second",
    [
        ("A1", "F1"),
        ("A1", "A2"),
        ("E1", "F1"),
        ("A63", "A62"),
    ],
)
def test_terminal_strip_isolation(first, second):
    assert breadboard_hole_group(first) != breadboard_hole_group(second)


def test_power_rail_sections_are_connected_internally():
    assert breadboard_hole_group("P1-1") == breadboard_hole_group("P1-25")
    assert breadboard_hole_group("P1-26") == breadboard_hole_group("P1-50")


def test_power_rail_sections_are_split():
    assert breadboard_hole_group("P1-25") != breadboard_hole_group("P1-26")


def test_different_power_rails_are_isolated():
    assert breadboard_hole_group("P1-1") != breadboard_hole_group("P2-1")
    assert breadboard_hole_group("P3-1") != breadboard_hole_group("P4-1")


def test_two_holes_on_same_strip_resolve_to_same_analog_node():
    circuit = breadboard_circuit("A1", "E1")
    ir = compile_analog_ir(circuit)

    elements = {element.instance_id: element for element in ir.elements}

    assert elements["V1"].nodes[0] == elements["R1"].nodes[0]


def test_centre_gap_keeps_two_strips_separate():
    circuit = breadboard_circuit("A1", "F1")
    ir = compile_analog_ir(circuit)

    elements = {element.instance_id: element for element in ir.elements}

    assert elements["V1"].nodes[0] != elements["R1"].nodes[0]


def test_power_rail_split_creates_separate_nodes():
    circuit = breadboard_circuit("P1-25", "P1-26")
    ir = compile_analog_ir(circuit)

    elements = {element.instance_id: element for element in ir.elements}

    assert elements["V1"].nodes[0] != elements["R1"].nodes[0]


def test_multiple_breadboards_are_electrically_independent():
    circuit = breadboard_circuit("A1", "E1", second_board=True)
    ir = compile_analog_ir(circuit)

    elements = {element.instance_id: element for element in ir.elements}

    assert elements["V1"].nodes[0] != elements["R1"].nodes[0]


def test_breadboard_is_not_emitted_as_spice_element():
    circuit = breadboard_circuit("A1", "E1")
    ir = compile_analog_ir(circuit)

    assert all(
        element.model_id != "physical.breadboard_830"
        for element in ir.elements
    )


def test_structural_analysis_accepts_valid_breadboard_endpoints():
    circuit = Experiment(
        components=[
            component("physical.breadboard_830", "BB1"),
        ],
        connections=[
            wire("C1", hole("BB1", "A1"), hole("BB1", "E1")),
        ],
    )

    report = analyze_experiment(circuit)

    assert report.status == "READY"
    assert not any(
        diagnostic.code == "ENDPOINT_KIND_UNSUPPORTED"
        for diagnostic in report.diagnostics
    )


def test_structural_analysis_rejects_invalid_hole():
    circuit = Experiment(
        components=[
            component("physical.breadboard_830", "BB1"),
        ],
        connections=[
            wire("C1", hole("BB1", "A0"), hole("BB1", "E1")),
        ],
    )

    report = analyze_experiment(circuit)

    assert report.status == "INVALID_CIRCUIT"
    assert any(
        diagnostic.code == "BREADBOARD_HOLE_INVALID"
        for diagnostic in report.diagnostics
    )


def test_structural_analysis_rejects_non_breadboard_component():
    circuit = Experiment(
        components=[
            component("passive.resistor", "R1", {"resistance": 1000}),
        ],
        connections=[
            wire("C1", hole("R1", "A1"), hole("R1", "E1")),
        ],
    )

    report = analyze_experiment(circuit)

    assert report.status == "INVALID_CIRCUIT"
    assert any(
        diagnostic.code == "BREADBOARD_MODEL_INVALID"
        for diagnostic in report.diagnostics
    )
