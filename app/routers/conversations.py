from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.db.models import Conversation, Message

router = APIRouter(tags=["conversations"])

class CreateConversationOut(BaseModel):
    conversation_id: str

@router.post("/conversations", response_model=CreateConversationOut)
async def create_conversation(db: AsyncSession = Depends(get_db)):
    c = Conversation(state=None)
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return {"conversation_id": str(c.id)}

class AddMessageIn(BaseModel):
    role: str
    content: str
    meta: dict | None = None

@router.post("/conversations/{conversation_id}/messages")
async def add_message(conversation_id: str, payload: AddMessageIn, db: AsyncSession = Depends(get_db)):
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="conversation_id non valido")

    c = await db.get(Conversation, cid)
    if not c:
        raise HTTPException(status_code=404, detail="Conversation non trovata")

    m = Message(conversation_id=cid, role=payload.role, content=payload.content, meta=payload.meta)
    db.add(m)
    await db.commit()
    await db.refresh(m)
    return {"ok": True, "message_id": str(m.id)}

@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, db: AsyncSession = Depends(get_db)):
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="conversation_id non valido")

    q = (
        select(Conversation)
        .where(Conversation.id == cid)
        .options(selectinload(Conversation.messages))
    )
    c = (await db.execute(q)).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Conversation non trovata")

    # ultimi 20 messaggi
    msgs = sorted(c.messages, key=lambda x: x.created_at)[-20:]
    return {
        "conversation_id": str(c.id),
        "created_at": c.created_at.isoformat(),
        "state": c.state,
        "messages": [
            {
                "id": str(m.id),
                "created_at": m.created_at.isoformat(),
                "role": m.role,
                "content": m.content,
                "meta": m.meta,
            }
            for m in msgs
        ],
    }
