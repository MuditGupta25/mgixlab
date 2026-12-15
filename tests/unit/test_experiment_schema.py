import json

from mgixlab.experiments import (
    ComponentInstance, Connection, Endpoint, Experiment,
    experiment_from_json, experiment_to_json,
)
from mgixlab.experiments.serialization import load_experiment, save_experiment
from mgixlab.models import ComponentModelDefinition, PortDefinition


def test_normal_experiment_round_trip():
    experiment = Experiment(
        id="exp-001",
        components=[
            ComponentInstance(
                id="r1",
                model_id="passive.resistor",
                parameters={"resistance": 1000},
            )
        ],
        analyses=[{"type": "dc_operating_point"}],
    )
    restored = experiment_from_json(experiment_to_json(experiment))
    assert restored.components[0].model_id == "passive.resistor"
    assert restored.components[0].parameters["resistance"] == 1000


def test_unknown_component_model_is_preserved():
    experiment = Experiment(
        components=[{"id": "u1", "model_id": "future.quantum_device"}]
    )
    restored = experiment_from_json(experiment_to_json(experiment))
    assert restored.components[0].model_id == "future.quantum_device"


def test_incomplete_and_unusual_connections_are_preserved():
    experiment = Experiment(connections=[
        {"id": "wire-1", "endpoints": [
            {"kind": "port", "component_id": "missing", "port_id": "x"}
        ]},
        {"id": "wire-2", "endpoints": [
            {"kind": "alien_interface", "payload": {"frequency": "unknown"}}
        ]},
        {"id": "wire-3", "endpoints": []},
    ])
    restored = experiment_from_json(experiment_to_json(experiment))
    assert len(restored.connections) == 3
    assert restored.connections[0].endpoints[0].component_id == "missing"
    assert restored.connections[1].endpoints[0].kind == "alien_interface"
    assert restored.connections[1].endpoints[0].payload["frequency"] == "unknown"
    assert restored.connections[2].endpoints == []


def test_unknown_fields_survive_round_trip():
    raw = {
        "id": "exp-ext",
        "components": [{
            "id": "x1",
            "model_id": "vendor.custom",
            "vendor_blob": {"a": 7},
        }],
        "future_top_level_feature": {"enabled": True},
    }
    restored = experiment_from_json(json.dumps(raw))
    encoded = json.loads(experiment_to_json(restored))
    assert encoded["future_top_level_feature"] == {"enabled": True}
    assert encoded["components"][0]["vendor_blob"] == {"a": 7}


def test_save_and_load_file(tmp_path):
    experiment = Experiment(id="file-test", name="Persistence test")
    path = save_experiment(experiment, tmp_path / "nested" / "experiment.json")
    loaded = load_experiment(path)
    assert loaded.id == "file-test"
    assert loaded.name == "Persistence test"


def test_model_definition_is_separate_from_instance():
    definition = ComponentModelDefinition(
        id="passive.resistor",
        name="Resistor",
        category="passive",
        ports=[
            PortDefinition(id="a", domain="electrical"),
            PortDefinition(id="b", domain="electrical"),
        ],
    )
    instance = ComponentInstance(
        id="r1", model_id=definition.id, parameters={"resistance": 220}
    )
    assert definition.ports[0].domain == "electrical"
    assert instance.model_id == definition.id
    assert not hasattr(instance, "supported_analyses")


def test_endpoint_can_be_constructed_directly():
    endpoint = Endpoint(kind="port", component_id="r1", port_id="a")
    connection = Connection(id="c1", endpoints=[endpoint])
    assert connection.endpoints[0].component_id == "r1"
