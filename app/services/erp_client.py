from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import itertools

@dataclass
class FakeProject:
    id: int
    name: str
    description: str | None = None

@dataclass
class FakeTask:
    id: int
    project_id: int
    name: str
    description: str | None = None
    due_date: str | None = None
    assignee: str | None = None

class FakeERPClient:
    """
    Simula API ERP. Domani lo sostituisci con un vero client HTTP verso il gestionale.
    """
    def __init__(self):
        self._project_id = itertools.count(1)
        self._task_id = itertools.count(1)
        self.projects: dict[int, FakeProject] = {}
        self.tasks: dict[int, FakeTask] = {}

    async def create_project(self, name: str, description: str | None):
        pid = next(self._project_id)
        p = FakeProject(id=pid, name=name, description=description)
        self.projects[pid] = p
        return {"ok": True, "project": {"id": p.id, "name": p.name, "description": p.description}}

    async def list_projects(self):
        items = [{"id": p.id, "name": p.name, "description": p.description} for p in self.projects.values()]
        return {"ok": True, "projects": items}

    async def add_task_to_project(self, project_id: int, task_name: str, task_description: str | None, due_date: str | None, assignee: str | None):
        if project_id not in self.projects:
            return {"ok": False, "error": f"Progetto {project_id} non trovato"}

        tid = next(self._task_id)
        t = FakeTask(id=tid, project_id=project_id, name=task_name, description=task_description, due_date=due_date, assignee=assignee)
        self.tasks[tid] = t
        return {
            "ok": True,
            "task": {
                "id": t.id,
                "project_id": t.project_id,
                "name": t.name,
                "description": t.description,
                "due_date": t.due_date,
                "assignee": t.assignee,
            },
        }
