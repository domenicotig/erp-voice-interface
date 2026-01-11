from __future__ import annotations

from itertools import product
from typing import Any
from app.actions.base import Action
from app.catalog.specs import ActionSpec, ParamSpec
from app.services.fake_erp import FakeERP

class InventoryMovementsAdd(Action):
    def __init__(self, erp: FakeERP):
        self.erp = erp
        self.spec = ActionSpec(
            domain="inventory",
            name="movement.add",
            description="Aggiunge un movimento di magazzino, spostando prodotti da una location a un'altra",
            required_params=[
                ParamSpec("product", "Nome del prodotto", True),
                ParamSpec("warehouse", "Nome del magazzino", True),
                ParamSpec("location_from", "Nome della location da cui sottrarre il prodotto", True),
                ParamSpec("location_to", "Nome della location nel quale viene versata la quantità di prodotto", True),
                ParamSpec("quantity", "Quantità del prodotto movimentato", True)
            ],
            optional_params=[ParamSpec("description", "Descrizione del movimento", False)],
        )

    #nella validazione possiamo pensare di mettere il fatto che dal nome del prodotto lo si deve trovare...
    def validate(self, params: dict[str, Any]):
        ok, missing, normalized = super().validate(params)

        # quantity deve essere int
        if "quantity" in normalized and normalized.get("quantity") is not None:
            try:
                normalized["quantity"] = int(normalized["quantity"])
            except Exception:
                return False, ["quantity (deve essere un intero)"], normalized
        #supponiamo che da product trovo product_id
        product_id = 10
        normalized["product_id"] = product_id
        #stessa cosa per warehouse e location
        warehouse_id = 100
        normalized["warehouse_id"] = warehouse_id
        location_from_id = 200
        normalized["location_from_id"] = location_from_id
        location_to_id = 300
        normalized["location_to_id"] = location_to_id

        return ok, missing, normalized

    async def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self.erp.add_inventory_movement(
            product_id=params["product_id"],
            warehouse_id=params["warehouse_id"],
            location_from_id=params["location_from_id"],
            location_to_id=params["location_to_id"],
            quantity=params["quantity"],
            description=params.get("description"),
        )
