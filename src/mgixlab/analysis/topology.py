from collections import defaultdict
from pydantic import Field
from mgixlab.core.base import ExtensibleModel
from mgixlab.experiments.schema import Experiment
from mgixlab.experiments.breadboard import breadboard_hole_group
from mgixlab.components import discover_component_bundles

_CANONICAL_PORT_MAP: dict[tuple[str, str], str] = {}
for _mid, _b in discover_component_bundles().items():
    for _p in _b.ports:
        for _al in _p.aliases:
            _CANONICAL_PORT_MAP[(_mid, _al)] = _p.id


class TopologyNet(ExtensibleModel):
    id: str
    endpoint_refs: list[str] = Field(default_factory=list)
    connection_ids: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)


class TopologyReport(ExtensibleModel):
    nets: list[TopologyNet] = Field(default_factory=list)
    unresolved_endpoints: list[dict] = Field(default_factory=list)


class DisjointSet:
    def __init__(self):
        self.parent: dict[str, str] = {}

    def add(self, item: str):
        self.parent.setdefault(item, item)

    def find(self, item: str) -> str:
        self.add(item)
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, a: str, b: str):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def endpoint_reference(endpoint, comp_model_map: dict[str, str] | None = None) -> str | None:
    if endpoint.kind == "port":
        if endpoint.component_id and endpoint.port_id:
            mid = (comp_model_map or {}).get(endpoint.component_id, "")
            pid = _CANONICAL_PORT_MAP.get((mid, endpoint.port_id), endpoint.port_id)
            return f"port:{endpoint.component_id}:{pid}"
    elif endpoint.kind == "junction":
        if endpoint.junction_id:
            return f"junction:{endpoint.junction_id}"

    elif endpoint.kind == "breadboard_hole":
        if endpoint.breadboard_id and endpoint.hole_id:
            try:
                group = breadboard_hole_group(endpoint.hole_id)
            except ValueError:
                return None

            return f"breadboard:{endpoint.breadboard_id}:{group}"

    return None


def build_topology(experiment: Experiment) -> TopologyReport:
    """Build connected nets without assuming every domain is electrical."""
    sets = DisjointSet()
    connections_by_endpoint = defaultdict(set)
    domains_by_endpoint = defaultdict(set)
    unresolved = []

    comp_model_map = {c.id: (c.model_id or '') for c in experiment.components if c.id}

    for connection in experiment.connections:
        refs = []
        for index, endpoint in enumerate(connection.endpoints):
            ref = endpoint_reference(endpoint, comp_model_map)
            if ref is None:
                unresolved.append({
                    "connection_id": connection.id,
                    "endpoint_index": index,
                    "endpoint": endpoint.model_dump(),
                })
                continue
            refs.append(ref)
            sets.add(ref)
            if connection.domain:
                domains_by_endpoint[ref].add(connection.domain)
            connections_by_endpoint[ref].add(connection.id or "<unnamed>")

        for ref in refs[1:]:
            sets.union(refs[0], ref)

    groups = defaultdict(set)
    for ref in sets.parent:
        groups[sets.find(ref)].add(ref)

    nets = []
    for index, refs in enumerate(groups.values(), start=1):
        connection_ids = set()
        domains = set()
        for ref in refs:
            connection_ids.update(connections_by_endpoint[ref])
            domains.update(domains_by_endpoint[ref])
        nets.append(TopologyNet(
            id=f"net-{index}",
            endpoint_refs=sorted(refs),
            connection_ids=sorted(connection_ids),
            domains=sorted(domains),
        ))

    return TopologyReport(nets=nets, unresolved_endpoints=unresolved)
