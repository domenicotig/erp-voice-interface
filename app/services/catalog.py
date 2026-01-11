from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import Domain, ActionDefinition, ActionParamHint, PromptTemplate

class CatalogService:
    async def get_enabled_actions(self, db: AsyncSession):
        q = (
            select(ActionDefinition)
            .join(Domain, Domain.id == ActionDefinition.domain_id)
            .where(Domain.enabled == True, ActionDefinition.enabled == True)
        )
        return (await db.execute(q)).scalars().all()

    async def get_hints_for_actions(self, db: AsyncSession, action_ids: list):
        if not action_ids:
            return {}
        q = select(ActionParamHint).where(ActionParamHint.action_id.in_(action_ids), ActionParamHint.enabled == True)
        rows = (await db.execute(q)).scalars().all()
        out = {}
        for r in rows:
            out.setdefault(str(r.action_id), []).append({
                "param": r.param_name,
                "type": r.hint_type,
                "value": r.value,
                "weight": r.weight
            })
        return out

    async def get_prompt(self, db: AsyncSession, name: str) -> str | None:
        q = (
            select(PromptTemplate)
            .where(PromptTemplate.name == name, PromptTemplate.enabled == True)
            .order_by(PromptTemplate.version.desc())
            .limit(1)
        )
        p = (await db.execute(q)).scalar_one_or_none()
        return p.template if p else None

    def action_specs(self, actions, hints_map, assist_mode: bool):
        specs = []
        for a in actions:
            hints = hints_map.get(str(a.id), [])
            specs.append({
                "db_id": str(a.id),
                "name": a.action_name,
                "description": a.description,
                "required_params": a.required_params,
                "optional_params": a.optional_params,
                "generic_param_values": a.generic_param_values,
                "examples": a.examples if assist_mode else [],  # in assist_mode includi esempi
                "hints": hints if assist_mode else [],         # in assist_mode includi hints
            })
        return specs
