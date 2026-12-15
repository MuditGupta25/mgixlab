import pytest

from mgixlab.experiments import Experiment
from mgixlab.models import create_builtin_registry
from mgixlab.engines.analog import compile_analog_ir, generate_spice_netlist


def test_component_library_has_broad_catalogue():
    registry = create_builtin_registry()
    assert len(registry) >= 35
    for model_id in [
        "passive.resistor",
        "passive.capacitor",
        "passive.inductor",
        "source.voltage_ideal",
        "source.current_ideal",
        "semiconductor.diode",
        "semiconductor.bjt_npn",
        "semiconductor.mosfet_n",
        "semiconductor.opamp_ideal",
        "actuator.stepper_motor",
        "sensor.temperature",
        "digital.logic_gate",
        "memory.ram",
        "display.lcd_character",
        "mechanical.mass",
        "rf.antenna",
    ]:
        assert registry.get(model_id) is not None


def make_two_terminal_experiment(model_id, parameters, ports):
    # One terminal is grounded; the other remains a distinct floating node.
    components = [
        {"id": "X1", "model_id": model_id, "parameters": parameters},
        {"id": "GND", "model_id": "reference.electrical_ground"},
    ]
    connections = [{
        "id": "c1",
        "endpoints": [
            {"kind": "port", "component_id": "X1", "port_id": ports[0]},
            {"kind": "port", "component_id": "GND", "port_id": "gnd"},
        ],
    }]
    return Experiment(components=components, connections=connections)


@pytest.mark.parametrize(
    "model_id,parameters,ports,element_type,expected",
    [
        ("passive.resistor", {"resistance": 2200}, ["a", "b"], "R", "2200"),
        ("passive.capacitor", {"capacitance": 1e-6}, ["a", "b"], "C", "1e-06"),
        ("passive.inductor", {"inductance": 0.01}, ["a", "b"], "L", "0.01"),
        ("source.voltage_ideal", {"voltage": 12}, ["positive", "negative"], "V", "12"),
        ("source.current_ideal", {"current": 0.002}, ["positive", "negative"], "I", "0.002"),
    ],
)
def test_metadata_driven_spice_element_mapping(
    model_id, parameters, ports, element_type, expected
):
    experiment = make_two_terminal_experiment(model_id, parameters, ports)
    ir = compile_analog_ir(experiment)
    element = next(item for item in ir.elements if item.model_id == model_id)
    assert element.element_type == element_type
    assert expected in generate_spice_netlist(ir)


def test_diode_netlist_generation():
    experiment = make_two_terminal_experiment(
        "semiconductor.diode",
        {"saturation_current": 1e-14, "emission_coefficient": 1.0},
        ["anode", "cathode"],
    )
    netlist = generate_spice_netlist(compile_analog_ir(experiment))
    assert "DX1 " in netlist
    assert ".model MGIXD_X1 D(" in netlist


def test_catalogue_only_model_is_not_silently_ignored():
    experiment = Experiment(components=[
        {"id": "M1", "model_id": "mechanical.mass"}
    ])
    with pytest.raises(ValueError, match="No analog compiler mapping"):
        compile_analog_ir(experiment)


def test_parameterized_resistor_values_are_preserved():
    for value in (10, 100, 4700, 1e6):
        experiment = make_two_terminal_experiment(
            "passive.resistor", {"resistance": value}, ["a", "b"]
        )
        ir = compile_analog_ir(experiment)
        assert ir.elements[0].parameters["resistance"] == value
