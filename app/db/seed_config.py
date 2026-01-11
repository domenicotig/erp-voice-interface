from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import ActionConfig, ParamHint

async def seed_action_configs(db: AsyncSession):
    # Config per projects.create
    action_name = "projects.create"

    existing = await db.get(ActionConfig, action_name)
    if not existing:
        db.add(ActionConfig(
            action_name=action_name,
            enabled=True,
            generic_param_values={
                "_global": ["nuovo progetto", "progetto", "new project"],
                "name": ["nuovo progetto", "progetto"],
                "_require_in_text": ["name"],
            }
        ))
        await db.commit()

    # Hints: name
    hints = [
        ("name", "keyword", "chiamalo", 2),
        ("name", "keyword", "si chiama", 2),
        ("name", "keyword", "nome", 2),
        ("name", "keyword", "titolo", 2),
    ]
    for param_name, hint_type, value, weight in hints:
        q = select(ParamHint).where(
            ParamHint.action_name == action_name,
            ParamHint.param_name == param_name,
            ParamHint.hint_type == hint_type,
            ParamHint.value == value,
        )
        exists = (await db.execute(q)).scalar_one_or_none()
        if not exists:
            db.add(ParamHint(
                action_name=action_name,
                param_name=param_name,
                hint_type=hint_type,
                value=value,
                weight=weight,
                enabled=True
            ))
    await db.commit()
