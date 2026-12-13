from pydantic import BaseModel, ConfigDict


class ExtensibleModel(BaseModel):
    """Preserve fields unknown to the current MGIXLAB version."""
    model_config = ConfigDict(extra="allow", validate_assignment=True)
