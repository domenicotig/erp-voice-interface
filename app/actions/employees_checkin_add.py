from __future__ import annotations

from typing import Any
from app.actions.base import Action
from app.catalog.specs import ActionSpec, ParamSpec
from app.services.fake_erp import FakeERP

from datetime import datetime

class EmployeesCheckinAdd(Action):
    def __init__(self, erp: FakeERP):
        self.erp = erp
        self.spec = ActionSpec(
            domain="employees",
            name="checkin.add",
            description="Aggiungere la timbratura di un dipendente. Per timbratura si intende il fatto che il dipendente entra a lavoro, "
                        "quindi passa un badge indicando l'orario in cui è entrato. Possiamo pensare un nuovo ingresso in azienda"
                        "Tipicamente si indica il dipendente (nome e cognome) e la data di ingresso e l'orario.",
            required_params=[
                ParamSpec("employee", "Nome o cognome del dipendente", True),
                ParamSpec("date", "Data della timbratura", True),
                ParamSpec("hour", "Orario della timbratura", True)
            ],
            optional_params=[],
        )

    #nella validazione possiamo pensare di mettere il fatto che dal nome del prodotto lo si deve trovare...
    def validate(self, params: dict[str, Any]):
        ok, missing, normalized = super().validate(params)
        if "date" in normalized and normalized.get("date") is "oggi":
            try:
                normalized["date"] = datetime.now().strftime("%d/%m/%Y")
            except Exception:
                return False, ["date (deve essere una data nel formato YYYY-MM-DD)"], normalized

        #supponiamo che da product trovo employee_id
        employee_id = 3
        normalized["employee_id"] = employee_id

        return ok, missing, normalized

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.add_employees_checkin(
            employee_id=params["employee_id"],
            date=params["date"],
            hour=params["hour"]
        )
