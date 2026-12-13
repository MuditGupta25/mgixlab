from collections import Counter
from mgixlab.diagnostics.models import AnalysisReport, Diagnostic
from mgixlab.experiments.schema import Experiment
from mgixlab.models.registry import (
    ComponentModelRegistry, create_builtin_registry,
)
from mgixlab.analysis.topology import build_topology
from mgixlab.experiments.breadboard import breadboard_hole_group
from mgixlab.analysis.parameters import validate_parameters
from mgixlab.analysis.planning import create_analysis_plan


def analyze_experiment(
    experiment: Experiment,
    registry: ComponentModelRegistry | None = None,
) -> AnalysisReport:
    registry = registry or create_builtin_registry()
    diagnostics: list[Diagnostic] = []

    def add(code, severity, message, location=None, suggestion=None):
        diagnostics.append(Diagnostic(
            code=code,
            severity=severity,
            message=message,
            location=location or {},
            suggestion=suggestion,
        ))

    # Duplicate and missing component identifiers
    component_ids = [c.id for c in experiment.components if c.id]
    for identifier, count in Counter(component_ids).items():
        if count > 1:
            add(
                "COMPONENT_ID_DUPLICATE", "error",
                f"Component identifier '{identifier}' occurs {count} times.",
                {"component_id": identifier},
                "Give every component instance a unique identifier.",
            )

    component_by_id = {}
    model_by_component = {}

    for index, component in enumerate(experiment.components):
        location = {"component_index": index, "component_id": component.id}

        if not component.id:
            add(
                "COMPONENT_ID_MISSING", "error",
                "A component has no instance identifier.", location,
                "Assign a unique identifier to this component.",
            )
        elif component.id not in component_by_id:
            component_by_id[component.id] = component

        if not component.model_id:
            add(
                "MODEL_ID_MISSING", "error",
                "A component has no model identifier.", location,
                "Choose a component model or provide a model identifier.",
            )
            continue

        model = registry.get(component.model_id, component.model_version)
        model_by_component[component.id] = model

        if model is None:
            add(
                "MODEL_UNKNOWN", "warning",
                f"No registered model matches '{component.model_id}'"
                + (f" version '{component.model_version}'"
                   if component.model_version else "") + ".",
                location,
                "Register the model or install a library that provides it. "
                "The experiment has been preserved.",
            )
            continue

        # Check duplicate port identifiers on instance-defined ports.
        instance_port_ids = [
            p.id for p in component.ports if p.id
        ]
        for port_id, count in Counter(instance_port_ids).items():
            if count > 1:
                add(
                    "PORT_ID_DUPLICATE", "error",
                    f"Port identifier '{port_id}' occurs {count} times.",
                    {**location, "port_id": port_id},
                )

        diagnostics.extend(validate_parameters(component, model))
        allowed_parameters = {p.id for p in model.parameters}
        for parameter in component.parameters:
            if parameter not in allowed_parameters:
                add(
                    "PARAMETER_UNKNOWN", "warning",
                    f"Parameter '{parameter}' is not declared by model "
                    f"'{model.id}'.",
                    location | {"parameter": parameter},
                    "Check the parameter name or extend the model definition.",
                )

    # Duplicate connection identifiers
    connection_ids = [
        c.id for c in experiment.connections if c.id
    ]
    for identifier, count in Counter(connection_ids).items():
        if count > 1:
            add(
                "CONNECTION_ID_DUPLICATE", "error",
                f"Connection identifier '{identifier}' occurs {count} times.",
                {"connection_id": identifier},
            )

    # Resolve connection endpoints
    for c_index, connection in enumerate(experiment.connections):
        location = {
            "connection_index": c_index,
            "connection_id": connection.id,
        }

        if not connection.id:
            add(
                "CONNECTION_ID_MISSING", "error",
                "A connection has no identifier.", location,
            )

        if len(connection.endpoints) < 2:
            add(
                "CONNECTION_INCOMPLETE", "error",
                "A connection must contain at least two endpoints.",
                location,
                "Connect at least two endpoints or remove the incomplete wire.",
            )

        seen_endpoints = set()
        endpoint_domains = set()

        for e_index, endpoint in enumerate(connection.endpoints):
            e_location = location | {"endpoint_index": e_index}

            if endpoint.kind == "breadboard_hole":
                board_id = endpoint.breadboard_id
                hole_id = endpoint.hole_id

                if not board_id:
                    add(
                        "BREADBOARD_ID_MISSING", "error",
                        "A breadboard-hole endpoint has no breadboard identifier.",
                        e_location,
                    )
                    continue

                board = component_by_id.get(board_id)

                if board is None:
                    add(
                        "BREADBOARD_COMPONENT_UNKNOWN", "error",
                        f"Breadboard endpoint refers to missing component "
                        f"'{board_id}'.",
                        e_location,
                    )
                    continue

                board_model = model_by_component.get(board_id)

                if (
                    board_model is None
                    or not board_model.capabilities.get("physical_fixture")
                    or (board_model.id != "physical.breadboard_830" and not board_model.capabilities.get("physical_fixture"))
                ):
                    add(
                        "BREADBOARD_MODEL_INVALID", "error",
                        f"Component '{board_id}' is not an 830-point breadboard.",
                        e_location,
                    )
                    continue

                if not hole_id:
                    add(
                        "BREADBOARD_HOLE_MISSING", "error",
                        "A breadboard-hole endpoint has no hole identifier.",
                        e_location,
                    )
                    continue

                try:
                    group = breadboard_hole_group(hole_id)
                except ValueError:
                    add(
                        "BREADBOARD_HOLE_INVALID", "error",
                        f"'{hole_id}' is not a valid 830-point breadboard hole.",
                        e_location,
                        "Use A1-J63 or P1-1 through P4-50.",
                    )
                    continue

                endpoint_key = ("breadboard", board_id, group)

                if endpoint_key in seen_endpoints:
                    add(
                        "ENDPOINT_DUPLICATE", "warning",
                        f"Breadboard strip '{board_id}.{group}' appears "
                        "more than once in this connection.",
                        e_location,
                    )

                seen_endpoints.add(endpoint_key)
                endpoint_domains.add("electrical")
                continue

            if endpoint.kind != "port":
                if endpoint.kind == "junction":
                    if not endpoint.junction_id:
                        add(
                            "JUNCTION_ID_MISSING", "error",
                            "A junction endpoint has no junction identifier.",
                            e_location,
                        )
                    else:
                        add(
                            "JUNCTION_ANALYSIS_PENDING", "warning",
                            "Junction references are preserved, but junction "
                            "resolution is not implemented yet.",
                            e_location,
                        )
                else:
                    add(
                        "ENDPOINT_KIND_UNSUPPORTED", "warning",
                        f"Endpoint kind '{endpoint.kind}' is not currently "
                        "understood.",
                        e_location,
                        "A compatible endpoint resolver is required.",
                    )
                continue

            if not endpoint.component_id:
                add(
                    "ENDPOINT_COMPONENT_MISSING", "error",
                    "A port endpoint has no component identifier.",
                    e_location,
                )
                continue

            component = component_by_id.get(endpoint.component_id)
            if component is None:
                add(
                    "ENDPOINT_COMPONENT_UNKNOWN", "error",
                    f"Endpoint refers to missing component "
                    f"'{endpoint.component_id}'.",
                    e_location,
                )
                continue

            if not endpoint.port_id:
                add(
                    "ENDPOINT_PORT_MISSING", "error",
                    "A port endpoint has no port identifier.",
                    e_location,
                )
                continue

            model = model_by_component.get(component.id)

            # Instance-defined ports override model ports when supplied.
            if component.ports:
                port = next(
                    (p for p in component.ports if p.id == endpoint.port_id),
                    None,
                )
                port_domain = port.domain if port else None
                port_exists = port is not None
            elif model is not None:
                port = next(
                    (p for p in model.ports if p.id == endpoint.port_id),
                    None,
                )
                port_domain = port.domain if port else None
                port_exists = port is not None
            elif model is None:
                # Cannot verify a port on an unknown model.
                add(
                    "PORT_VALIDATION_DEFERRED", "info",
                    f"Cannot verify port '{endpoint.port_id}' because "
                    f"component model '{component.model_id}' is unknown.",
                    e_location,
                )
                port_exists = True
                port_domain = None
            else:
                port_exists = False
                port_domain = None

            if not port_exists:
                add(
                    "ENDPOINT_PORT_UNKNOWN", "error",
                    f"Component '{component.id}' has no declared port "
                    f"'{endpoint.port_id}'.",
                    e_location,
                    "Check the port identifier against the component model.",
                )
                continue

            endpoint_key = (endpoint.component_id, endpoint.port_id)
            if endpoint_key in seen_endpoints:
                add(
                    "ENDPOINT_DUPLICATE", "warning",
                    f"Endpoint '{endpoint.component_id}.{endpoint.port_id}' "
                    "appears more than once in this connection.",
                    e_location,
                )
            seen_endpoints.add(endpoint_key)

            if port_domain:
                endpoint_domains.add(port_domain)

        if connection.domain and endpoint_domains:
            for domain in endpoint_domains:
                if domain != connection.domain:
                    add(
                        "CONNECTION_DOMAIN_MISMATCH", "error",
                        f"Connection declares domain '{connection.domain}', "
                        f"but an endpoint belongs to '{domain}'.",
                        location,
                        "Use compatible domains or an explicit coupling model.",
                    )

        if len(endpoint_domains) > 1:
            add(
                "MIXED_DOMAIN_CONNECTION", "error",
                "A connection directly joins endpoints from different domains.",
                location,
                "Use an explicit cross-domain coupling model instead.",
            )

    topology = build_topology(experiment)
    analysis_plan = create_analysis_plan(experiment, registry)
    diagnostics.extend(analysis_plan.diagnostics)

    errors = any(d.severity == "error" for d in diagnostics)
    unsupported = any(
        d.code in {
            "MODEL_UNKNOWN",
            "ENDPOINT_KIND_UNSUPPORTED",
            "JUNCTION_ANALYSIS_PENDING",
            "ANALYSIS_UNSUPPORTED",
        }
        for d in diagnostics
    )

    status = (
        "INVALID_CIRCUIT" if errors
        else "UNSUPPORTED" if unsupported
        else "READY"
    )

    return AnalysisReport(
        status=status,
        diagnostics=diagnostics,
        component_count=len(experiment.components),
        connection_count=len(experiment.connections),
        topology_net_count=len(topology.nets),
    )
