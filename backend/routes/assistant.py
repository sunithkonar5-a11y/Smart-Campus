"""AI Campus Assistant API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.ai.assistant_service import ask_campus_assistant, serialize_chat
from backend.database import get_db
from backend.dependencies import get_current_user
from backend.models.assistant_chat import AssistantChat
from backend.models.user import User
from backend.schemas.assistant import AssistantAskRequest, AssistantChatOut
from backend.security import check_assistant_rate_limit

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


@router.post("/ask", response_model=AssistantChatOut)
def ask_assistant(
    payload: AssistantAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed, retry_after = check_assistant_rate_limit(current_user.id)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many assistant requests. Please wait {retry_after} seconds before asking again.",
            headers={"Retry-After": str(retry_after)},
        )
    chat = ask_campus_assistant(db, current_user, payload.question)
    return serialize_chat(chat)


@router.get("/history", response_model=list[AssistantChatOut])
def get_history(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chats = (
        db.query(AssistantChat)
        .filter(AssistantChat.user_id == current_user.id)
        .order_by(AssistantChat.created_at.asc())
        .limit(limit)
        .all()
    )
    return [serialize_chat(c) for c in chats]


@router.delete("/history")
def clear_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.query(AssistantChat).filter(AssistantChat.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Conversation history cleared."}
