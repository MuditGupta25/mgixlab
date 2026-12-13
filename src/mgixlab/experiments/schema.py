from __future__ import annotations

from typing import Any
from pydantic import Field, field_validator, model_validator
from mgixlab.core.base import ExtensibleModel

try:
    from mgixlab.experiments.breadboard import normalize_breadboard_hole
except ImportError:  # pragma: no cover - fallback for local/flat test runners
    from .breadboard import normalize_breadboard_hole


class Port(ExtensibleModel):
    id: str | None = None
    name: str | None = None
    domain: str | None = None
    interface: str | None = None
    direction: str | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class ComponentInstance(ExtensibleModel):
    id: str | None = None
    model_id: str | None = None
    model_version: str | None = None
    name: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    ports: list[Port] = Field(default_factory=list)
    initial_state: dict[str, Any] = Field(default_factory=dict)
    position: dict[str, float] | None = None
    rotation: float = 0.0

    # Optional mapping of component pin_id -> breadboard hole_id when seated directly into a board.
    breadboard_id: str | None = None
    breadboard_pins: dict[str, str] = Field(default_factory=dict)

    @field_validator("breadboard_pins", mode="before")
    @classmethod
    def _normalize_breadboard_pins(cls, value: Any) -> dict[str, str]:
        if not value:
            return {}
        if not isinstance(value, dict):
            raise ValueError("breadboard_pins must be a mapping of port_id -> hole_id.")
        normalized: dict[str, str] = {}
        for pin_id, hole_id in value.items():
            if hole_id is None or str(hole_id).strip() == "":
                continue
            normalized[str(pin_id)] = normalize_breadboard_hole(str(hole_id))
        return normalized


class Endpoint(ExtensibleModel):
    kind: str = "port"
    component_id: str | None = None
    port_id: str | None = None
    junction_id: str | None = None

    # Used by breadboard_hole (and perfboard_pad) endpoints.
    breadboard_id: str | None = None
    hole_id: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _infer_and_normalize_endpoint(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        payload = dict(data)
        raw_kind = payload.get("kind")
        hole_id = payload.get("hole_id")
        breadboard_id = payload.get("breadboard_id")
        component_id = payload.get("component_id")
        port_id = payload.get("port_id")
        junction_id = payload.get("junction_id")

        # Auto-infer kind when omitted or left at default "port"
        if raw_kind in (None, "", "port"):
            if hole_id is not None or breadboard_id is not None:
                payload["kind"] = "breadboard_hole"
            elif junction_id is not None and component_id is None and port_id is None:
                payload["kind"] = "junction"
            else:
                payload["kind"] = "port"

        kind = payload["kind"]

        if kind == "breadboard_hole":
            # Allow callers to specify the breadboard instance via either breadboard_id or component_id
            if not payload.get("breadboard_id") and component_id:
                payload["breadboard_id"] = component_id
            elif payload.get("breadboard_id") and not component_id:
                payload["component_id"] = payload["breadboard_id"]

            if hole_id is not None and str(hole_id).strip() != "":
                try:
                    payload["hole_id"] = normalize_breadboard_hole(str(hole_id))
                except ValueError:
                    payload["hole_id"] = str(hole_id).strip().upper()

        return payload


class Connection(ExtensibleModel):
    id: str | None = None
    endpoints: list[Endpoint] = Field(default_factory=list)
    domain: str | None = None
    color: str | None = None
    waypoints: list[dict[str, float]] = Field(default_factory=list)
    properties: dict[str, Any] = Field(default_factory=dict)

    @field_validator("endpoints", mode="before")
    @classmethod
    def _coerce_endpoints(cls, value: Any) -> list[Endpoint]:
        if not value:
            return []
        result: list[Endpoint] = []
        for item in value:
            if isinstance(item, Endpoint):
                result.append(item)
            elif isinstance(item, dict):
                result.append(Endpoint.model_validate(item))
            else:
                raise ValueError(f"Unsupported endpoint representation: {item!r}")
        return result


class Environment(ExtensibleModel):
    temperature: float | None = None
    pressure: float | None = None
    gravity: float | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class AnalysisRequest(ExtensibleModel):
    type: str
    settings: dict[str, Any] = Field(default_factory=dict)


class Experiment(ExtensibleModel):
    schema_version: str = "1.0"
    id: str | None = None
    name: str = "Untitled experiment"
    description: str = ""
    components: list[ComponentInstance] = Field(default_factory=list)
    connections: list[Connection] = Field(default_factory=list)
    environment: Environment = Field(default_factory=Environment)
    analyses: list[AnalysisRequest] = Field(default_factory=list)
    probes: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def get_component(self, component_id: str) -> ComponentInstance | None:
        for component in self.components:
            if component.id == component_id:
                return component
        return None

    def breadboard_ids(self) -> list[str]:
        return [
            component.id
            for component in self.components
            if component.id
            and (component.model_id or "").lower() == "physical.breadboard_830"
        ]
