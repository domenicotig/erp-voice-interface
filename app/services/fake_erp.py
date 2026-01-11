from __future__ import annotations
import itertools

class FakeERP:
    def __init__(self):
        self._project_id = itertools.count(1)
        self._task_id = itertools.count(1)
        self.projects: dict[int, dict] = {}
        self.tasks: dict[int, dict] = {}
        self._inventory_movement_id = itertools.count(1)
        self.inventory_movements: dict[int, dict] = {}
        self._employees_chekin_id = itertools.count(1)
        self.employees_checkins: dict[int, dict] = {}

    async def create_project(self, name: str, description: str | None):
        pid = next(self._project_id)
        self.projects[pid] = {"id": pid, "name": name, "description": description}
        return {"ok": True, "project": self.projects[pid]}

    async def list_projects(self):
        return {"ok": True, "projects": list(self.projects.values())}

    async def add_task(self, project_id: int, task_name: str, task_description: str | None):
        if project_id not in self.projects:
            return {"ok": False, "error": f"Progetto {project_id} non trovato"}

        tid = next(self._task_id)
        self.tasks[tid] = {
            "id": tid,
            "project_id": project_id,
            "name": task_name,
            "description": task_description
        }
        return {"ok": True, "task": self.tasks[tid]}

    async def add_inventory_movement(self, product_id: int, warehouse_id: int, location_from_id: int, location_to_id: int, quantity: int, description: str | None):
        #cose e controlli necessari
        #to do
        mid = next(self._inventory_movement_id)
        self.inventory_movements[mid] = {
            "id": mid,
            "product_id": product_id,
            "warehouse_id": warehouse_id,
            "location_from_id": location_from_id,
            "location_to_id": location_to_id,
            "quantity": quantity,
            "description": description
        }
        return {"ok": True, "inventory_movement": self.inventory_movements[mid]}

    async def add_employees_checkin(self, employee_id: int, date: str, hour: str | None):
        #cose e controlli necessari
        #to do
        cid = next(self._employees_chekin_id)
        self.employees_checkins[cid] = {
            "id": cid,
            "employee_id": employee_id,
            "date": date,
            "hour": hour
        }
        return {"ok": True, "inventory_movement": self.employees_checkins[cid]}
