from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(slots=True)
class PortSpec:
    id: str
    name: str
    domain: str = "electrical"
    interface: str = "passive"
    direction: str = "bidirectional"
    aliases: list[str] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ComponentBundle:
    """Self-contained definition + solver behavior for one component directory."""

    model_id: str
    name: str
    category: str
    aliases: list[str] = field(default_factory=list)
    ports: list[PortSpec] = field(default_factory=list)
    parameters: list[dict[str, Any]] = field(default_factory=list)
    capabilities: dict[str, Any] = field(default_factory=dict)
    supported_analyses: list[str] = field(
        default_factory=lambda: ["dc_operating_point", "transient", "ac_sweep", "dc_sweep"]
    )
    spice_handler: Callable[..., Any] | None = None
    behavioral_handler: Callable[..., Any] | None = None
    mcu_handler: Callable[..., Any] | None = None
    description: str = ""

    def all_port_ids(self) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for p in self.ports:
            for pid in [p.id, *p.aliases]:
                if pid not in seen:
                    seen.add(pid)
                    ordered.append(pid)
        return ordered
