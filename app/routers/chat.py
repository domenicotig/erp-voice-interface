from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

router = APIRouter()

class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str

@router.post("/chat")
async def chat(req: ChatRequest, request: Request, db: AsyncSession = Depends(get_db)):
    orchestrator = request.app.state.orchestrator
    return await orchestrator.handle_message(
        db=db,
        conversation_id=req.conversation_id,
        user_text=req.message,
    )
