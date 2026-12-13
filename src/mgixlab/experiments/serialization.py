from pathlib import Path
from mgixlab.experiments.schema import Experiment


def experiment_to_json(experiment: Experiment, *, indent: int = 2) -> str:
    return experiment.model_dump_json(indent=indent, exclude_none=False)


def experiment_from_json(source: str) -> Experiment:
    return Experiment.model_validate_json(source)


def save_experiment(experiment: Experiment, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        experiment_to_json(experiment) + "\n", encoding="utf-8"
    )
    return destination


def load_experiment(path: str | Path) -> Experiment:
    return experiment_from_json(
        Path(path).read_text(encoding="utf-8")
    )
