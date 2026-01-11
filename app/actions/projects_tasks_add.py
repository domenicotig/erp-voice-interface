from __future__ import annotations
from typing import Any
from app.actions.base import Action
from app.catalog.specs import ActionSpec, ParamSpec
from app.services.fake_erp import FakeERP

class ProjectsTasksAdd(Action):
    def __init__(self, erp: FakeERP):
        self.erp = erp
        self.spec = ActionSpec(
            domain="projects",
            name="tasks.add",
            description="Aggiunge un task a un progetto",
            required_params=[
                ParamSpec("project_id", "ID del progetto", True),
                ParamSpec("task_name", "Nome del task", True),
            ],
            optional_params=[
                ParamSpec("task_description", "Descrizione del task", False),
            ],
        )

    def validate(self, params: dict[str, Any]):
        ok, missing, normalized = super().validate(params)

        # project_id deve essere int
        if "project_id" in normalized and normalized.get("project_id") is not None:
            try:
                normalized["project_id"] = int(normalized["project_id"])
            except Exception:
                return False, ["project_id (deve essere un intero)"], normalized

        return ok, missing, normalized

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.add_task(
            project_id=params["project_id"],
            task_name=params["task_name"],
            task_description=params.get("task_description"),
        )
