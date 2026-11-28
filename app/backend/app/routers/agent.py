from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agent import ZeroFileAgent, get_llm
from ..config import get_settings
from ..db import get_db
from ..models import AgentConversation, User
from ..schemas import ChatIn, ChatOut, ConfirmIn
from ..security import get_current_user, get_optional_user
from ..services import DbAgentServices, audit
from ..tax.rules import get_rules

router = APIRouter(prefix="/agent", tags=["agent"])
settings = get_settings()
_llm = get_llm(settings)
MAX_HISTORY = 30  # keep prompts small and cheap


def _agent(db: Session) -> ZeroFileAgent:
    r = get_rules(settings.default_tax_year)
    return ZeroFileAgent(_llm, DbAgentServices(db), tax_year=f"{r.tax_year} ({r.assessment_year})")


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    conv = db.get(AgentConversation, body.conversation_id) if body.conversation_id else None
    if conv and conv.user_id and (not user or conv.user_id != user.id):
        conv = None  # never continue someone else's chat
    if not conv:
        conv = AgentConversation(user_id=user.id if user else None, history=[])
        db.add(conv)
        db.flush()
    history = (conv.history or [])[-MAX_HISTORY:]
    # After trimming, history must start with a plain user message (not a tool result)
    while history and not (history[0]["role"] == "user" and isinstance(history[0]["content"], str)):
        history = history[1:]
    result = _agent(db).chat(body.message, history, user.id if user else None,
                             language=body.language or (user.language if user else "English"))
    conv.history = result.history
    if user and not conv.user_id:
        conv.user_id = user.id
    db.commit()
    return ChatOut(reply=result.reply, conversation_id=conv.id, pending_actions=result.pending_actions,
                   tool_calls=result.tool_calls, engine=_llm.name)


@router.post("/confirm")
def confirm(body: ConfirmIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.action.get("tool") not in ("start_filing", "request_ca_help"):
        raise HTTPException(400, "This action can't be confirmed.")
    out = _agent(db).confirm(body.action, user.id)
    audit(db, user, "agent.confirm", "agent", None, tool=body.action.get("tool"))
    db.commit()
    return out
