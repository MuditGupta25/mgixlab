from pydantic import Field
from mgixlab.core.base import ExtensibleModel


class AnalogNode(ExtensibleModel):
    id: str
    reference: bool = False


class AnalogElement(ExtensibleModel):
    instance_id: str
    model_id: str
    element_type: str
    positive_node: str
    negative_node: str
    nodes: list[str] = Field(default_factory=list)
    parameters: dict = Field(default_factory=dict)


class AnalogCircuitIR(ExtensibleModel):
    nodes: list[AnalogNode] = Field(default_factory=list)
    elements: list[AnalogElement] = Field(default_factory=list)
    reference_node: str = "0"
    analysis_type: str = "dc_operating_point"
    analysis_settings: dict = Field(default_factory=dict)
    transient_vectors: list[tuple[str, str, str]] = Field(default_factory=list)
