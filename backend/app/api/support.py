"""Help chatbot: answers how-to / problem questions about ProofPath. FREE for users (no credits), with a daily cap.
Uses AI when configured, otherwise falls back to FAQ matching (clearly labelled)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.ratelimit import limit
from ..core.security import utcnow
from ..ai import provider as ai
from ..ml.skills import cosine
from ..models import AiUsage, User
from ..services import get_setting
from ..support_kb import faq, kb_text
from .deps import current_user

router = APIRouter()
DAILY_LIMIT = 30
SYSTEM = ("You are the ProofPath AI help assistant. Answer the user's question about using the ProofPath website ONLY from the KNOWLEDGE below. "
          "Be short, friendly and give step-by-step instructions when helpful. If the answer is not in the knowledge, say you are not sure and suggest contacting the site owner. "
          "Never ask for or repeat passwords, API keys or card numbers. Do not give legal, medical or financial advice. Do not promise jobs, ATS results or refunds. "
          "You cannot see the user's account data.\n\nKNOWLEDGE:\n")

class Turn(BaseModel): role: str; content: str = Field(max_length=500)
class Ask(BaseModel): message: str = Field(min_length=1, max_length=500); history: list[Turn] = []

def faq_reply(question: str) -> str:
    scored = sorted(((cosine(question, q + " " + a), a) for q, a in faq()), reverse=True)
    if scored and scored[0][0] > 0.3: return scored[0][1]
    return "I couldn't find an answer to that in my help notes. Please check the Help & Support page or contact the site owner."

@router.post("/support/chat", dependencies=[Depends(limit("support", 12, 60))])
def support_chat(b: Ask, u: User = Depends(current_user), db: Session = Depends(get_db)):
    ai_on = settings.ai_configured and get_setting(db, "ai_enabled", "true") == "true"
    if ai_on:
        today = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        used = db.scalar(select(func.count()).select_from(AiUsage).where(AiUsage.user_id == u.id, AiUsage.feature == "support", AiUsage.created_at >= today))
        if used >= DAILY_LIMIT: return {"reply": "You've reached today's help-chat limit. Please check the Help & Support page, or try again tomorrow.", "mode": "limit"}
        hist = [{"role": t.role, "content": t.content} for t in b.history[-6:] if t.role in ("user", "assistant")]
        try:
            text, a, c = ai.complete(SYSTEM + kb_text(), hist + [{"role": "user", "content": b.message}], 350)
            db.add(AiUsage(user_id=u.id, feature="support", tokens_in=a, tokens_out=c, credits=0)); db.commit()   # credits=0: support is free
            return {"reply": text, "mode": "ai"}
        except ai.AIError:
            pass   # fall through to the FAQ answer
    return {"reply": faq_reply(b.message), "mode": "faq"}
