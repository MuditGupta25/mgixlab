import math

from mgixlab.diagnostics.models import Diagnostic
from mgixlab.experiments.schema import ComponentInstance
from mgixlab.models.definitions import ComponentModelDefinition


def validate_parameters(
    component: ComponentInstance,
    model: ComponentModelDefinition,
) -> list[Diagnostic]:
    diagnostics = []
    supplied = component.parameters

    for definition in model.parameters:
        key = definition.id
        location = {
            "component_id": component.id,
            "parameter": key,
        }

        if key not in supplied:
            if definition.default is not None and isinstance(supplied, dict):
                supplied[key] = definition.default
                continue
            if definition.required:
                diagnostics.append(Diagnostic(
                    code="PARAMETER_REQUIRED",
                    severity="error",
                    message=f"Required parameter '{key}' is missing.",
                    location=location,
                    suggestion=f"Provide a value for '{key}'.",
                ))
            continue

        value = supplied[key]

        if definition.data_type == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                diagnostics.append(Diagnostic(
                    code="PARAMETER_TYPE_INVALID",
                    severity="error",
                    message=f"Parameter '{key}' must be numeric.",
                    location=location,
                ))
                continue

            if not math.isfinite(value):
                diagnostics.append(Diagnostic(
                    code="PARAMETER_NOT_FINITE",
                    severity="error",
                    message=f"Parameter '{key}' must be finite.",
                    location=location,
                ))
                continue

            constraints = definition.constraints

            checks = [
                ("minimum_exclusive", lambda v, b: v > b),
                ("minimum", lambda v, b: v >= b),
                ("maximum_exclusive", lambda v, b: v < b),
                ("maximum", lambda v, b: v <= b),
            ]

            for constraint, check in checks:
                if constraint in constraints:
                    bound = constraints[constraint]
                    if not check(value, bound):
                        diagnostics.append(Diagnostic(
                            code="PARAMETER_OUT_OF_RANGE",
                            severity="error",
                            message=(
                                f"Parameter '{key}' violates "
                                f"constraint '{constraint}' ({bound})."
                            ),
                            location=location,
                            suggestion="Check the component parameter value.",
                        ))

    return diagnostics
