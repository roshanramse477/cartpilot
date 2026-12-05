from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings

router = APIRouter(tags=["chat"])


class ChatIn(BaseModel):
    user_id: str
    session_id: str = "default"
    message: str


@router.post("/chat")
async def chat(body: ChatIn):
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message is empty")
    if not settings.google_api_key:
        raise HTTPException(status_code=503, detail="AI is not configured: GOOGLE_API_KEY missing")
    from app.agent import chat as run_chat  # imported lazily so the rest of the API works without ADK

    try:
        return await run_chat(body.user_id, body.session_id, body.message.strip())
    except Exception as e:  # surface a clean error to the UI
        raise HTTPException(status_code=502, detail="The AI assistant had a problem: %s" % type(e).__name__)
