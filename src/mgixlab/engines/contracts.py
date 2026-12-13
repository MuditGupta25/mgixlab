from typing import Any, Literal
from pydantic import Field

from mgixlab.core.base import ExtensibleModel
from mgixlab.diagnostics.models import Diagnostic


SimulationStatus = Literal[
    "VALID",
    "INVALID_CIRCUIT",
    "UNSUPPORTED",
    "NUMERICAL_FAILURE",
    "VALID_UNEXPECTED",
]


class EngineCapability(ExtensibleModel):
    domain: str
    analyses: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)


class SimulationRequest(ExtensibleModel):
    experiment_id: str | None = None
    experiment: Any | None = None
    analysis_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    engine_preference: str | None = None


class Measurement(ExtensibleModel):
    name: str
    value: float
    unit: str
    location: dict[str, Any] = Field(default_factory=dict)


class MeasurementSeries(ExtensibleModel):
    """Ordered sampled data produced by transient and sweep analyses."""

    name: str
    unit: str
    x_name: str = "time"
    x_unit: str = "s"
    x: list[float] = Field(default_factory=list)
    y: list[float] = Field(default_factory=list)
    location: dict[str, Any] = Field(default_factory=dict)

    def validate_lengths(self):
        if len(self.x) != len(self.y):
            raise ValueError("MeasurementSeries x and y arrays must have equal lengths.")


class SimulationResult(ExtensibleModel):
    status: SimulationStatus
    engine_id: str | None = None
    engine_version: str | None = None
    analysis_type: str
    measurements: list[Measurement] = Field(default_factory=list)
    series: list[MeasurementSeries] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    raw_output: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
