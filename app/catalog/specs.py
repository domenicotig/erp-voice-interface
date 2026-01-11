from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True)
class ParamSpec:
    name: str
    description: str
    required: bool = True

@dataclass(frozen=True)
class ActionSpec:
    """
    ActionSpec è la "firma" dell'azione: cosa fa e quali parametri accetta.
    """
    domain: str                 # es: "projects"
    name: str                   # es: "create"
    description: str
    required_params: list[ParamSpec] = field(default_factory=list)
    optional_params: list[ParamSpec] = field(default_factory=list)

    @property
    def full_name(self) -> str:
        return f"{self.domain}.{self.name}"

    def required_param_names(self) -> list[str]:
        return [p.name for p in self.required_params]

    def optional_param_names(self) -> list[str]:
        return [p.name for p in self.optional_params]
