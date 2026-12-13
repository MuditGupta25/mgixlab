import argparse
import json
import sys

from mgixlab.experiments.serialization import load_experiment
from mgixlab.analysis.structural import analyze_experiment
from mgixlab.analysis.topology import build_topology
from mgixlab.models.registry import create_builtin_registry


def inspect_experiment(path: str) -> int:
    try:
        experiment = load_experiment(path)
    except Exception as exc:
        print(f"Could not load experiment: {exc}", file=sys.stderr)
        return 2

    registry = create_builtin_registry()
    report = analyze_experiment(experiment, registry)
    topology = build_topology(experiment)

    output = {
        "experiment": {
            "id": experiment.id,
            "name": experiment.name,
        },
        "analysis": report.model_dump(),
        "topology": topology.model_dump(),
        "registered_models": len(registry),
        "simulation_executed": False,
    }

    print(json.dumps(output, indent=2))
    return 1 if report.status == "INVALID_CIRCUIT" else 0


def main():
    parser = argparse.ArgumentParser(prog="mgixlab")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser(
        "inspect", help="Inspect an experiment without simulating it."
    )
    inspect_parser.add_argument("experiment_file")

    args = parser.parse_args()

    if args.command == "inspect":
        raise SystemExit(inspect_experiment(args.experiment_file))


if __name__ == "__main__":
    main()
