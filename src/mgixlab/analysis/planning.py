from pydantic import Field

from mgixlab.core.base import ExtensibleModel
from mgixlab.diagnostics.models import Diagnostic
from mgixlab.experiments.schema import Experiment
from mgixlab.models.registry import ComponentModelRegistry


class AnalysisPlan(ExtensibleModel):
    supported: bool
    requested_analyses: list[str] = Field(default_factory=list)
    executable_analyses: list[str] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)


def create_analysis_plan(
    experiment: Experiment,
    registry: ComponentModelRegistry,
) -> AnalysisPlan:
    diagnostics = []
    requested = [analysis.type for analysis in experiment.analyses]
    executable = []

    for analysis_type in requested:
        unsupported_components = []

        for component in experiment.components:
            model = registry.get(component.model_id, component.model_version)

            if model is None:
                unsupported_components.append(
                    component.id or "<unnamed>"
                )
                continue

            # A physical breadboard participates in topology, not as a
            # numerical simulation element.
            if model.capabilities.get("physical_fixture"):
                continue

            if analysis_type not in model.supported_analyses:
                unsupported_components.append(component.id)

        if unsupported_components:
            diagnostics.append(Diagnostic(
                code="ANALYSIS_UNSUPPORTED",
                severity="warning",
                message=(
                    f"Analysis '{analysis_type}' is not supported by "
                    f"components: {', '.join(unsupported_components)}."
                ),
                location={"analysis": analysis_type},
                suggestion="Choose a supported analysis or suitable models.",
            ))
        else:
            executable.append(analysis_type)

    return AnalysisPlan(
        supported=not diagnostics,
        requested_analyses=requested,
        executable_analyses=executable,
        diagnostics=diagnostics,
    )
