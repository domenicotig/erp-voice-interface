from __future__ import annotations
from typing import Any
from app.actions.base import Action
from app.catalog.specs import ActionSpec
from app.services.fake_erp import FakeERP

class ProjectsList(Action):
    def __init__(self, erp: FakeERP):
        self.erp = erp
        self.spec = ActionSpec(
            domain="projects",
            name="list",
            description="Elenca i progetti",
            required_params=[],
            optional_params=[],
        )

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.list_projects()
