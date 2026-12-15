from mgixlab.engines.analog.ngspice import NgspiceEngine
from mgixlab.engines.contracts import SimulationRequest
from mgixlab.experiments.schema import Experiment


def test_ngspice_transient_rc_charging():
    experiment = Experiment(
        id="rc-tran",
        name="RC Transient Test",
        components=[
            {"id": "V1", "model_id": "source.voltage_ideal", "parameters": {"voltage": 5.0}},
            {"id": "R1", "model_id": "passive.resistor", "parameters": {"resistance": 1000.0}},
            {"id": "C1", "model_id": "passive.capacitor", "parameters": {"capacitance": 1e-6}},
            {"id": "G1", "model_id": "reference.electrical_ground"},
        ],
        connections=[
            {"id": "W1", "endpoints": [{"kind": "port", "component_id": "V1", "port_id": "positive"}, {"kind": "port", "component_id": "R1", "port_id": "a"}]},
            {"id": "W2", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "b"}, {"kind": "port", "component_id": "C1", "port_id": "a"}]},
            {"id": "W3", "endpoints": [{"kind": "port", "component_id": "C1", "port_id": "b"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
            {"id": "W4", "endpoints": [{"kind": "port", "component_id": "V1", "port_id": "negative"}, {"kind": "port", "component_id": "G1", "port_id": "gnd"}]},
        ],
    )
    engine = NgspiceEngine()
    result = engine.execute(
        SimulationRequest(
            experiment_id="rc-tran",
            analysis_type="transient",
            experiment=experiment,
            parameters={"time_step": 0.0005, "stop_time": 0.01, "initial_conditions": False},
        )
    )
    assert result.status == "VALID"
    assert len(result.series) >= 2
    assert len(result.series[0].x) > 10
    assert result.series[0].x[-1] > 0.009
