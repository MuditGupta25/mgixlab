from typing import Any
from pydantic import Field
from mgixlab.core.base import ExtensibleModel


class PortDefinition(ExtensibleModel):
    id: str
    name: str | None = None
    domain: str
    interface: str | None = None
    direction: str | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class ParameterDefinition(ExtensibleModel):
    id: str
    name: str | None = None
    data_type: str = "number"
    default: Any = None
    required: bool = False
    unit: str | None = None
    description: str = ""
    constraints: dict[str, Any] = Field(default_factory=dict)


class ComponentModelDefinition(ExtensibleModel):
    id: str
    version: str = "1.0"
    name: str
    category: str
    description: str = ""
    ports: list[PortDefinition] = Field(default_factory=list)
    parameters: list[ParameterDefinition] = Field(default_factory=list)
    supported_analyses: list[str] = Field(default_factory=list)
    capabilities: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
