from abc import ABC, abstractmethod

from mgixlab.engines.contracts import (
    EngineCapability,
    SimulationRequest,
    SimulationResult,
)


class SimulationEngine(ABC):
    engine_id: str
    engine_version: str

    @abstractmethod
    def capabilities(self) -> list[EngineCapability]:
        raise NotImplementedError

    @abstractmethod
    def execute(self, request: SimulationRequest) -> SimulationResult:
        raise NotImplementedError
