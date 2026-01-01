from app.services.erp_client import FakeERPClient
from app.actions.project_create import CreateProjectAction
from app.actions.task_add import AddTaskToProjectAction
from app.actions.project_list import ListProjectsAction

def build_actions(erp: FakeERPClient):
    actions = [
        CreateProjectAction(erp),
        AddTaskToProjectAction(erp),
        ListProjectsAction(erp),
    ]
    return {a.spec.name: a for a in actions}
