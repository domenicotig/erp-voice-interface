from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass
class ActionSpec:
    name: str
    description: str
    required_params: dict[str, str]   # param -> descrizione
    optional_params: dict[str, str]   # param -> descrizione

class ActionError(Exception):
    pass

class Action:
    spec: ActionSpec

    def validate(self, params: dict[str, Any]) -> tuple[bool, list[str], dict[str, Any]]:
        """
        Hard validation.
        Returns: (ok, missing_required, normalized_params)
        """
        missing = [p for p in self.spec.required_params.keys() if not params.get(p)]
        # normalizzazione base (override nei figli se serve)
        normalized = dict(params)
        return (len(missing) == 0, missing, normalized)

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
