from __future__ import annotations
from typing import Any
from app.catalog.specs import ActionSpec

class Action:
    spec: ActionSpec

    def validate(self, params: dict[str, Any]) -> tuple[bool, list[str], dict[str, Any]]:
        """
        Hard validation: controlla required + normalizzazioni base.
        Ritorna (ok, missing, normalized_params)
        """
        missing = []
        normalized = dict(params)

        # required missing
        for p in self.spec.required_params:
            v = normalized.get(p.name)
            if v is None or (isinstance(v, str) and not v.strip()):
                missing.append(p.name)

        return (len(missing) == 0, missing, normalized)

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
