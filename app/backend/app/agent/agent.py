"""The agent loop: think → call tools → answer.  Max a few tool rounds per user message."""
import json
from dataclasses import dataclass, field

from ..pii import asks_for_secret, mask_text
from .llm import LLM
from .prompts import SAFE_REPLACEMENT, SYSTEM_PROMPT
from .tools import TOOL_SPECS, AgentServices, run_tool

MAX_TOOL_ROUNDS = 4


@dataclass
class AgentReply:
    reply: str
    pending_actions: list = field(default_factory=list)  # actions the user must confirm in the UI
    tool_calls: list = field(default_factory=list)       # for audit / debugging
    history: list = field(default_factory=list)          # updated conversation (Anthropic format)


class ZeroFileAgent:
    def __init__(self, llm: LLM, services: AgentServices | None = None, tax_year: str = "FY 2025-26 (AY 2026-27)"):
        self.llm = llm
        self.services = services
        self.tax_year = tax_year

    def chat(self, message: str, history: list | None = None, user_id: str | None = None,
             language: str = "English") -> AgentReply:
        system = SYSTEM_PROMPT.format(language=language, tax_year=self.tax_year)
        messages = list(history or [])
        messages.append({"role": "user", "content": mask_text(message)})

        pending, calls = [], []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self.llm.complete(system, messages, TOOL_SPECS)
            messages.append({"role": "assistant", "content": resp.content})
            if not resp.tool_calls:
                break
            results = []
            for tc in resp.tool_calls:
                try:
                    out = run_tool(tc["name"], tc["input"], user_id, self.services)
                except Exception as exc:  # a tool must never crash the chat
                    out = {"error": "tool_failed", "message": str(exc)[:200]}
                if out.get("needs_confirmation"):
                    pending.append(out["action"])
                calls.append({"name": tc["name"], "input": tc["input"], "ok": "error" not in out})
                results.append({"type": "tool_result", "tool_use_id": tc["id"], "content": json.dumps(out, default=str)})
            messages.append({"role": "user", "content": results})
        else:
            messages.append({"role": "assistant", "content": [{"type": "text", "text":
                "Sorry, that took too many steps. Could you rephrase, or tap 'Talk to a CA'?"}]})

        reply = self._last_text(messages)
        if asks_for_secret(reply):
            reply = SAFE_REPLACEMENT
        return AgentReply(reply=reply, pending_actions=pending, tool_calls=calls, history=messages)

    def confirm(self, action: dict, user_id: str) -> dict:
        """Run an action the user confirmed in the UI (no LLM needed)."""
        args = {**action.get("args", {}), "confirmed": True}
        return run_tool(action["tool"], args, user_id, self.services)

    @staticmethod
    def _last_text(messages) -> str:
        for m in reversed(messages):
            if m["role"] == "assistant":
                c = m["content"]
                if isinstance(c, str):
                    return c
                text = "".join(b.get("text", "") for b in c if b.get("type") == "text").strip()
                if text:
                    return text
        return ""
