import json
from pathlib import Path

from fastapi.testclient import TestClient

from mgixlab.api.app import app


client = TestClient(app)


def load_example():
    path = Path(__file__).resolve().parents[2] / "examples" / "dc_resistor_grounded.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["engine"] == "ngspice"


def test_models_endpoint():
    response = client.get("/api/models")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 3
    assert len(data["models"]) >= 3


def test_example_endpoint():
    response = client.get("/api/examples/dc-resistor")
    assert response.status_code == 200
    assert "components" in response.json()


def test_inspect_endpoint():
    response = client.post(
        "/api/experiments/inspect",
        json=load_example(),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["simulation_executed"] is False
    assert data["component_count"] >= 2
    assert "analysis" in data


def test_simulation_endpoint_runs_ngspice():
    response = client.post(
        "/api/simulate",
        json={
            "experiment": load_example(),
            "analysis_type": "dc_operating_point",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["simulation_executed"] is True
    assert data["status"] == "VALID"
    assert data["result"]["engine_id"] == "ngspice"


def test_simulation_rejects_missing_experiment():
    response = client.post("/api/simulate", json={})
    assert response.status_code == 422
