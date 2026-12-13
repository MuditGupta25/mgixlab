from typing import Any, Literal
from pydantic import Field
from mgixlab.core.base import ExtensibleModel


class Diagnostic(ExtensibleModel):
    code: str
    severity: Literal["error", "warning", "info"]
    message: str
    location: dict[str, Any] = Field(default_factory=dict)
    suggestion: str | None = None


class AnalysisReport(ExtensibleModel):
    status: Literal["INVALID_CIRCUIT", "UNSUPPORTED", "READY"]
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    component_count: int = 0
    connection_count: int = 0
    topology_net_count: int = 0

    @property
    def error_count(self) -> int:
        return sum(d.severity == "error" for d in self.diagnostics)

    @property
    def warning_count(self) -> int:
        return sum(d.severity == "warning" for d in self.diagnostics)
