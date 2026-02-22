"""Chat API endpoint — REST interface to HAL's brain."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from hal.api.deps import get_ctx
from hal.core.context import AppContext
from hal.models.api import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    ctx: AppContext = Depends(get_ctx),
) -> ChatResponse:
    session_id = req.session_id or str(uuid.uuid4())

    # Get or create brain router
    brain_router = ctx.get("brain_router")
    if not brain_router:
        return ChatResponse(
            response="I'm not fully initialized yet. Please try again in a moment.",
            session_id=session_id,
        )

    try:
        response_text = await brain_router.process(req.message)
        return ChatResponse(
            response=response_text,
            session_id=session_id,
        )
    except Exception as e:
        return ChatResponse(
            response=f"I encountered an error: {e}",
            session_id=session_id,
        )
