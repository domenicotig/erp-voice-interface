from __future__ import annotations
from typing import Dict
from app.actions.base import Action
from app.services.fake_erp import FakeERP

from app.actions.projects_create import ProjectsCreate
from app.actions.projects_list import ProjectsList
from app.actions.projects_tasks_add import ProjectsTasksAdd
from app.actions.inventory_movements_add import InventoryMovementsAdd
from app.actions.employees_checkin_add import EmployeesCheckinAdd

def build_registry() -> Dict[str, Action]:
    """
    Ritorna un dict: full_action_name -> Action instance
    es: "projects.create" -> ProjectsCreate(...)
    """
    erp = FakeERP()

    actions = [
        ProjectsCreate(erp),
        ProjectsList(erp),
        ProjectsTasksAdd(erp),
        InventoryMovementsAdd(erp),
        EmployeesCheckinAdd(erp)
    ]

    return {a.spec.full_name: a for a in actions}
