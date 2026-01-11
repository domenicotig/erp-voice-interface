from app.services.erp_client import FakeERPClient
from app.actions.projects_create import ProjectsCreate
from app.actions.projects_tasks_add import ProjectsTasksAdd
from app.actions.projects_list import ProjectsList
from app.actions.inventory_movements_add import InventoryMovementsAdd
from app.actions.employees_checkin_add import EmployeesCheckinAdd

def build_actions(erp: FakeERPClient):
    actions = [
        ProjectsCreate(erp),
        ProjectsTasksAdd(erp),
        ProjectsList(erp),
        InventoryMovementsAdd(erp),
        EmployeesCheckinAdd(erp)
    ]
    return {a.spec.name: a for a in actions}
