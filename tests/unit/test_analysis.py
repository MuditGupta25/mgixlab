from mgixlab.experiments import Experiment
from mgixlab.analysis import analyze_experiment, build_topology
from mgixlab.models import create_builtin_registry


def test_builtin_registry_contains_initial_models():
    registry = create_builtin_registry()
    assert len(registry) >= 41
    assert registry.get("passive.resistor") is not None
    assert registry.get("source.voltage_ideal") is not None


def test_unknown_model_is_unsupported_not_invalid():
    experiment = Experiment(components=[
        {"id": "x1", "model_id": "future.unknown"}
    ])
    report = analyze_experiment(experiment)
    assert report.status == "UNSUPPORTED"
    assert any(d.code == "MODEL_UNKNOWN" for d in report.diagnostics)


def test_missing_component_endpoint_is_invalid():
    experiment = Experiment(connections=[{
        "id": "c1",
        "endpoints": [
            {"kind": "port", "component_id": "missing", "port_id": "a"},
            {"kind": "port", "component_id": "missing2", "port_id": "b"},
        ],
    }])
    report = analyze_experiment(experiment)
    assert report.status == "INVALID_CIRCUIT"
    assert report.error_count >= 2


def test_unknown_port_is_detected():
    experiment = Experiment(
        components=[{"id": "r1", "model_id": "passive.resistor"}],
        connections=[{
            "id": "c1",
            "endpoints": [
                {"kind": "port", "component_id": "r1", "port_id": "wrong"},
                {"kind": "port", "component_id": "r1", "port_id": "a"},
            ],
        }],
    )
    report = analyze_experiment(experiment)
    assert any(d.code == "ENDPOINT_PORT_UNKNOWN" for d in report.diagnostics)
    assert report.status == "INVALID_CIRCUIT"


def test_domain_mismatch_is_detected():
    experiment = Experiment(
        components=[
            {
                "id": "r1",
                "model_id": "passive.resistor",
                "ports": [
                    {"id": "a", "domain": "electrical"},
                    {"id": "b", "domain": "electrical"},
                ],
            }
        ],
        connections=[{
            "id": "c1",
            "domain": "mechanical",
            "endpoints": [
                {"kind": "port", "component_id": "r1", "port_id": "a"},
                {"kind": "port", "component_id": "r1", "port_id": "b"},
            ],
        }],
    )
    report = analyze_experiment(experiment)
    assert any(d.code == "CONNECTION_DOMAIN_MISMATCH" for d in report.diagnostics)


def test_incomplete_connection_is_detected():
    experiment = Experiment(connections=[{
        "id": "c1",
        "endpoints": [
            {"kind": "port", "component_id": "r1", "port_id": "a"}
        ],
    }])
    report = analyze_experiment(experiment)
    assert any(d.code == "CONNECTION_INCOMPLETE" for d in report.diagnostics)


def test_topology_joins_shared_endpoints():
    experiment = Experiment(connections=[
        {
            "id": "c1",
            "domain": "electrical",
            "endpoints": [
                {"kind": "port", "component_id": "r1", "port_id": "a"},
                {"kind": "port", "component_id": "r2", "port_id": "a"},
            ],
        },
        {
            "id": "c2",
            "domain": "electrical",
            "endpoints": [
                {"kind": "port", "component_id": "r2", "port_id": "a"},
                {"kind": "port", "component_id": "r3", "port_id": "b"},
            ],
        },
    ])
    topology = build_topology(experiment)
    assert len(topology.nets) == 1
    assert len(topology.nets[0].endpoint_refs) == 3
    assert set(topology.nets[0].connection_ids) == {"c1", "c2"}


def test_unknown_endpoint_is_preserved_and_reported():
    experiment = Experiment(connections=[{
        "id": "c1",
        "endpoints": [
            {"kind": "alien", "data": "preserve me"},
            {"kind": "port", "component_id": "r1", "port_id": "a"},
        ],
    }])
    topology = build_topology(experiment)
    assert len(topology.unresolved_endpoints) == 1
    assert topology.unresolved_endpoints[0]["endpoint"]["data"] == "preserve me"


def test_valid_known_model_experiment_is_ready():
    experiment = Experiment(
        components=[
            {"id": "r1", "model_id": "passive.resistor",
             "parameters": {"resistance": 1000}},
            {"id": "r2", "model_id": "passive.resistor",
             "parameters": {"resistance": 220}},
        ],
        connections=[{
            "id": "c1",
            "domain": "electrical",
            "endpoints": [
                {"kind": "port", "component_id": "r1", "port_id": "a"},
                {"kind": "port", "component_id": "r2", "port_id": "a"},
            ],
        }],
    )
    report = analyze_experiment(experiment)
    assert report.status == "READY"
    assert report.error_count == 0
