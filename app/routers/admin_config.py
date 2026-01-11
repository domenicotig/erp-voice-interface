from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.security import require_admin
from app.db.session import get_db
from app.db.models import ActionConfig, ParamHint

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

def _ensure_action_exists(request: Request, action_name: str):
    registry = request.app.state.registry
    if action_name not in registry:
        raise HTTPException(status_code=404, detail=f"Azione '{action_name}' non esiste nel registry")

@router.get("/actions")
async def list_actions(request: Request):
    registry = request.app.state.registry
    # ritorniamo solo metadata dal codice
    out = []
    for name, action in registry.items():
        spec = action.spec
        out.append({
            "action_name": name,
            "domain": spec.domain,
            "description": spec.description,
            "required_params": [p.name for p in spec.required_params],
            "optional_params": [p.name for p in spec.optional_params],
        })
    return {"actions": sorted(out, key=lambda x: x["action_name"])}

class ActionConfigIn(BaseModel):
    enabled: bool = True
    generic_param_values: dict = Field(default_factory=dict)

@router.put("/actions/{action_name}/config")
async def upsert_action_config(action_name: str, payload: ActionConfigIn, request: Request, db: AsyncSession = Depends(get_db)):
    _ensure_action_exists(request, action_name)

    existing = await db.get(ActionConfig, action_name)
    if existing:
        existing.enabled = payload.enabled
        existing.generic_param_values = payload.generic_param_values
    else:
        db.add(ActionConfig(
            action_name=action_name,
            enabled=payload.enabled,
            generic_param_values=payload.generic_param_values
        ))
    await db.commit()
    return {"ok": True}

@router.get("/actions/{action_name}/config")
async def get_action_config(action_name: str, request: Request, db: AsyncSession = Depends(get_db)):
    _ensure_action_exists(request, action_name)
    existing = await db.get(ActionConfig, action_name)
    if not existing:
        return {"action_name": action_name, "enabled": True, "generic_param_values": {}}
    return {
        "action_name": existing.action_name,
        "enabled": existing.enabled,
        "generic_param_values": existing.generic_param_values or {},
    }

class HintIn(BaseModel):
    param_name: str
    hint_type: str  # keyword|prefix|regex
    value: str
    weight: int = 1
    enabled: bool = True

@router.post("/actions/{action_name}/hints")
async def add_hint(action_name: str, payload: HintIn, request: Request, db: AsyncSession = Depends(get_db)):
    _ensure_action_exists(request, action_name)

    h = ParamHint(
        action_name=action_name,
        param_name=payload.param_name,
        hint_type=payload.hint_type,
        value=payload.value,
        weight=payload.weight,
        enabled=payload.enabled
    )
    db.add(h)
    await db.commit()
    return {"ok": True}

@router.get("/actions/{action_name}/hints")
async def list_hints(action_name: str, request: Request, db: AsyncSession = Depends(get_db)):
    _ensure_action_exists(request, action_name)

    q = select(ParamHint).where(ParamHint.action_name == action_name, ParamHint.enabled == True)
    rows = (await db.execute(q)).scalars().all()
    return {
        "action_name": action_name,
        "hints": [
            {"param_name": r.param_name, "hint_type": r.hint_type, "value": r.value, "weight": r.weight, "enabled": r.enabled}
            for r in rows
        ]
    }
