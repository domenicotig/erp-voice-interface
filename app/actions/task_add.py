from typing import Any
from app.actions.base import Action, ActionSpec
from app.services.erp_client import FakeERPClient

class AddTaskToProjectAction(Action):
    spec = ActionSpec(
        name="project.task.add",
        description="Aggiunge un task a un progetto",
        required_params={
            "project_id": "ID del progetto",
            "task_name": "Nome del task",
        },
        optional_params={
            "task_description": "Descrizione del task",
            "due_date": "Scadenza (YYYY-MM-DD)",
            "assignee": "Assegnatario",
        },
    )

    def __init__(self, erp: FakeERPClient):
        self.erp = erp

    def validate(self, params: dict[str, Any]):
        ok, missing, normalized = super().validate(params)

        # hard validation project_id int
        if "project_id" in normalized and normalized.get("project_id") is not None:
            try:
                normalized["project_id"] = int(normalized["project_id"])
            except Exception:
                return False, ["project_id (deve essere un numero intero)"], normalized

        # due_date basic format check (light)
        if normalized.get("due_date") and len(str(normalized["due_date"])) != 10:
            return False, ["due_date (formato YYYY-MM-DD)"], normalized

        return ok, missing, normalized

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.add_task_to_project(
            project_id=params["project_id"],
            task_name=params["task_name"],
            task_description=params.get("task_description"),
            due_date=params.get("due_date"),
            assignee=params.get("assignee"),
        )
