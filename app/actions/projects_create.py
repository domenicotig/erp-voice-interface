from __future__ import annotations
from typing import Any
from app.actions.base import Action
from app.catalog.specs import ActionSpec, ParamSpec
from app.services.fake_erp import FakeERP

class ProjectsCreate(Action):
    def __init__(self, erp: FakeERP):
        self.erp = erp
        self.spec = ActionSpec(
            domain="projects",
            name="create",
            description="Crea un nuovo progetto",
            required_params=[ParamSpec("name", "Nome del progetto", True)],
            optional_params=[ParamSpec("description", "Descrizione del progetto", False)],
        )

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.create_project(
            name=params["name"],
            description=params.get("description"),
        )
