from typing import Any
from app.actions.base import Action, ActionSpec
from app.services.erp_client import FakeERPClient

class ListProjectsAction(Action):
    spec = ActionSpec(
        name="project.list",
        description="Restituisce la lista dei progetti",
        required_params={},
        optional_params={},
    )

    def __init__(self, erp: FakeERPClient):
        self.erp = erp

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.list_projects()
