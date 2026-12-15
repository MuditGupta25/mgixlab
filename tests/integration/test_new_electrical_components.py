import pytest

from mgixlab.experiments.schema import (
    ComponentInstance,
    Connection,
    Endpoint,
    Experiment,
)
from mgixlab.models.registry import create_builtin_registry
from mgixlab.engines.analog.compiler import compile_analog_ir
from mgixlab.engines.analog.netlist import generate_spice_netlist


def component(model_id, component_id, parameters=None, initial_state=None):
    return ComponentInstance(
        id=component_id,
        model_id=model_id,
        parameters=parameters or {},
        initial_state=initial_state or {},
    )


def connection(connection_id, *terminals):
    return Connection(
        id=connection_id,
        endpoints=[
            Endpoint(
                kind="port",
                component_id=component_id,
                port_id=port_id,
            )
            for component_id, port_id in terminals
        ],
    )


def experiment(components, connections):
    return Experiment(
        name="New component integration test",
        components=components,
        connections=connections,
    )


def led_circuit():
    return experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component("semiconductor.led", "LED1"),
            component("reference.electrical_ground", "GND"),
        ],
        [
            connection("C1", ("V1", "positive"), ("R1", "a")),
            connection("C2", ("R1", "b"), ("LED1", "anode")),
            connection("C3", ("LED1", "cathode"), ("GND", "gnd")),
            connection("C4", ("V1", "negative"), ("GND", "gnd")),
        ],
    )


def potentiometer_circuit(position=0.5):
    return experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component(
                "passive.potentiometer",
                "POT1",
                {"resistance": 10000, "position": position},
            ),
            component("reference.electrical_ground", "GND"),
        ],
        [
            connection("C1", ("V1", "positive"), ("POT1", "a")),
            connection("C2", ("POT1", "b"), ("GND", "gnd")),
            connection("C3", ("V1", "negative"), ("GND", "gnd")),
        ],
    )


def bjt_circuit():
    return experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "RC", {"resistance": 1000}),
            component("passive.resistor", "RB", {"resistance": 100000}),
            component("semiconductor.bjt_npn", "Q1"),
            component("reference.electrical_ground", "GND"),
        ],
        [
            connection("C1", ("V1", "positive"), ("RC", "a"), ("RB", "a")),
            connection("C2", ("RC", "b"), ("Q1", "collector")),
            connection("C3", ("RB", "b"), ("Q1", "base")),
            connection("C4", ("Q1", "emitter"), ("GND", "gnd")),
            connection("C5", ("V1", "negative"), ("GND", "gnd")),
        ],
    )


def push_button_circuit(pressed):
    return experiment(
        [
            component("source.voltage_ideal", "V1", {"voltage": 5}),
            component("passive.resistor", "R1", {"resistance": 1000}),
            component(
                "switch.push_button_no",
                "SW1",
                initial_state={"pressed": pressed},
            ),
            component("reference.electrical_ground", "GND"),
        ],
        [
            connection("C1", ("V1", "positive"), ("R1", "a")),
            connection("C2", ("R1", "b"), ("SW1", "a")),
            connection("C3", ("SW1", "b"), ("GND", "gnd")),
            connection("C4", ("V1", "negative"), ("GND", "gnd")),
        ],
    )


def test_all_five_selected_models_are_registered():
    registry = create_builtin_registry()

    expected = [
        "semiconductor.led",
        "passive.potentiometer",
        "semiconductor.bjt_npn",
        "switch.push_button_no",
        "physical.breadboard_830",
    ]

    for model_id in expected:
        assert registry.get(model_id) is not None, model_id


def test_led_compiles_to_diode_model():
    ir = compile_analog_ir(led_circuit())
    netlist = generate_spice_netlist(ir)

    assert "DLED1" in netlist
    assert ".model MGIXD_LED1 D(" in netlist
    assert "Is=" in netlist
    assert "N=" in netlist


def test_potentiometer_compiles_to_two_resistances():
    ir = compile_analog_ir(potentiometer_circuit(0.25))
    netlist = generate_spice_netlist(ir)

    assert "RPOT1_AW" in netlist
    assert "RPOT1_WB" in netlist
    assert "2500" in netlist
    assert "7500" in netlist


def test_potentiometer_wiper_endpoint_is_supported():
    ir = compile_analog_ir(potentiometer_circuit(0.0))
    netlist = generate_spice_netlist(ir)

    assert "RPOT1_WB" in netlist
    assert "RPOT1_AW" not in netlist


def test_npn_bjt_compiles_as_three_terminal_transistor():
    ir = compile_analog_ir(bjt_circuit())
    netlist = generate_spice_netlist(ir)

    assert "Q1 " in netlist
    assert ".model MGIXQ_Q1 NPN(" in netlist
    assert "Bf=" in netlist
    assert "Vaf=" in netlist


def test_push_button_open_state_does_not_create_short():
    ir = compile_analog_ir(push_button_circuit(False))
    netlist = generate_spice_netlist(ir)

    assert "SW1" not in netlist
    assert "R1" in netlist


def test_push_button_pressed_state_connects_terminals():
    ir = compile_analog_ir(push_button_circuit(True))
    netlist = generate_spice_netlist(ir)

    assert "R1" in netlist
    resistor_line = next(
        line for line in netlist.splitlines()
        if line.startswith("R1 ")
    )
    nodes = resistor_line.split()

    # The resistor's second terminal must be the reference node
    # after the pressed switch joins its terminals.
    assert nodes[2] == "0"
