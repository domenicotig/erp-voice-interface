from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import ActionConfig, ParamHint

class ActionConfigService:
    async def get_config(self, db: AsyncSession, action_name: str) -> dict:
        cfg = await db.get(ActionConfig, action_name)
        return {
            "enabled": cfg.enabled if cfg else True,
            "generic_param_values": cfg.generic_param_values if cfg and cfg.generic_param_values else {},
        }

    async def get_hints(self, db: AsyncSession, action_name: str) -> list[dict]:
        q = select(ParamHint).where(ParamHint.action_name == action_name, ParamHint.enabled == True)
        rows = (await db.execute(q)).scalars().all()
        return [
            {"param_name": r.param_name, "hint_type": r.hint_type, "value": r.value, "weight": r.weight}
            for r in rows
        ]
