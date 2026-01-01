from typing import Any
from app.actions.base import Action, ActionSpec
from app.services.erp_client import FakeERPClient

class CreateProjectAction(Action):
    spec = ActionSpec(
        name="project.create",
        description="Crea un nuovo progetto ERP",
        required_params={"name": "Nome del progetto"},
        optional_params={"description": "Descrizione del progetto"},
    )

    def __init__(self, erp: FakeERPClient):
        self.erp = erp

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.create_project(
            name=params["name"],
            description=params.get("description"),
        )
