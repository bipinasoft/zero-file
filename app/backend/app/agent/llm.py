"""LLM providers behind one small interface.

- AnthropicLLM: Claude with tool use (set ANTHROPIC_API_KEY).
- OfflineLLM:   rule-based fallback so the app and tests work without any API key.

Messages use the Anthropic format: {"role": "user"|"assistant", "content": str | [blocks]}.
"""
import json
import re
import uuid
from dataclasses import dataclass, field


@dataclass
class LLMResponse:
    content: list                      # assistant content blocks (text / tool_use)
    tool_calls: list = field(default_factory=list)   # [{"id", "name", "input"}]

    @property
    def text(self) -> str:
        return "".join(b.get("text", "") for b in self.content if b.get("type") == "text").strip()


class LLM:
    name = "base"

    def complete(self, system: str, messages: list, tools: list) -> LLMResponse:  # pragma: no cover
        raise NotImplementedError


class AnthropicLLM(LLM):
    name = "anthropic"

    def __init__(self, api_key: str, model: str, max_tokens: int = 1024):
        import anthropic  # imported lazily so the package is optional
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    def complete(self, system, messages, tools):
        resp = self.client.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=system, messages=messages, tools=tools,
        )
        blocks = [b.model_dump(exclude_none=True) for b in resp.content]
        calls = [{"id": b["id"], "name": b["name"], "input": b.get("input", {})} for b in blocks if b["type"] == "tool_use"]
        return LLMResponse(content=blocks, tool_calls=calls)


# ---------------------------------------------------------------- offline fallback

_NUM_RE = re.compile(r"(₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|l\b|k\b|thousand|crore|cr\b)?", re.IGNORECASE)


def _to_rupees(num: str, unit: str | None) -> float:
    v = float(num.replace(",", ""))
    u = (unit or "").lower()
    if u.startswith(("lakh", "lac")) or u == "l":
        v *= 1_00_000
    elif u in ("k", "thousand"):
        v *= 1_000
    elif u.startswith("cr"):
        v *= 1_00_00_000
    return v


def parse_income_facts(text: str) -> dict:
    """Very small parser: '6 lakh salary, TDS 18,000, age 62' → dict of facts."""
    facts: dict = {}
    for clause in re.split(r"(?<!\d),|,(?!\d)|[;\n]|\band\b|\bpar\b|\bwith\b", text, flags=re.IGNORECASE):
        c = clause.lower()
        m = _NUM_RE.search(c)
        if not m:
            continue
        if re.search(r"\bage\b|years? old|\byrs?\b|\bsaal\b", c):
            facts["age"] = int(float(m.group(2).replace(",", "")))
            continue
        amount = _to_rupees(m.group(2), m.group(3))
        if re.search(r"tds|deduct|\bcut\b|katt?a|tcs", c):
            facts["tds_paid"] = amount
        elif re.search(r"interest|\bfd\b|fixed deposit|byaj", c):
            facts["interest_income"] = amount
        elif re.search(r"business|shop|freelanc|gig|delivery|driver|consult|dukaan", c):
            facts["business_income"] = amount
            facts["is_presumptive_business"] = True
        elif re.search(r"capital gain|shares? sold|stock|mutual fund", c):
            facts["capital_gains"] = amount
        elif re.search(r"80c|ppf|elss|lic", c):
            facts["deductions_80c"] = amount
        elif re.search(r"salary|pension|earn|income|ctc|kamai|vetan|tankha|package", c):
            facts["salary_income"] = amount
    return facts


def _fmt(v) -> str:
    v = round(float(v or 0))
    s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if v < 0 else "") + "₹" + s


class OfflineLLM(LLM):
    """Deterministic assistant used when no LLM key is configured (also used in tests)."""
    name = "offline"

    def complete(self, system, messages, tools):
        last = messages[-1]
        # A tool just ran → turn its result into a friendly answer.
        if isinstance(last["content"], list) and any(b.get("type") == "tool_result" for b in last["content"]):
            block = next(b for b in last["content"] if b.get("type") == "tool_result")
            tool_name = self._tool_name_for(messages, block["tool_use_id"])
            data = json.loads(block["content"]) if isinstance(block["content"], str) else block["content"]
            return LLMResponse(content=[{"type": "text", "text": self._answer(tool_name, data)}])

        text = last["content"] if isinstance(last["content"], str) else " ".join(
            b.get("text", "") for b in last["content"] if b.get("type") == "text")
        low = text.lower()

        def call(name, inp):
            tid = f"toolu_{uuid.uuid4().hex[:12]}"
            return LLMResponse(content=[{"type": "tool_use", "id": tid, "name": name, "input": inp}],
                               tool_calls=[{"id": tid, "name": name, "input": inp}])

        if re.search(r"password|otp", low):
            return LLMResponse(content=[{"type": "text", "text":
                "Please never share your income-tax password or OTP, not even with us. ZeroFile doesn't need them. "
                "Tell me your yearly income and TDS, and I'll check whether you need to file."}])
        if re.search(r"\b(ca|chartered accountant|expert|call me|talk to)\b", low):
            return call("request_ca_help", {"topic": "general", "note": text[:300]})
        if re.search(r"start|file (it|now|my)|begin|go ahead", low):
            return call("start_filing", {"plan": "nil"})
        if re.search(r"my filings?|status|track", low):
            return call("list_my_filings", {})
        for term in ("ais", "26as", "tds", "87a", "nil return", "e-verify", "new regime", "old regime",
                     "itr-1", "itr-4", "belated", "refund"):
            if re.search(r"what is|what's|meaning|explain|kya hai", low) and term in low:
                return call("explain_term", {"term": term})
        facts = parse_income_facts(text)
        if facts:
            if re.search(r"regime|old or new|new or old|compare", low):
                return call("compare_regimes", facts)
            return call("check_eligibility", facts)
        return LLMResponse(content=[{"type": "text", "text":
            "Hi! I'm the ZeroFile Assistant. Tell me your yearly income and any TDS cut, "
            "for example: \"6 lakh salary, TDS 18,000\". I'll tell you if you need to file and how much refund you can get."}])

    @staticmethod
    def _tool_name_for(messages, tool_use_id):
        for m in reversed(messages):
            if m["role"] == "assistant" and isinstance(m["content"], list):
                for b in m["content"]:
                    if b.get("type") == "tool_use" and b.get("id") == tool_use_id:
                        return b["name"]
        return ""

    @staticmethod
    def _answer(tool, d) -> str:
        if d.get("error") == "login_required":
            return d.get("message", "Please log in first.")
        if d.get("needs_confirmation"):
            what = "start your filing" if d["action"]["tool"] == "start_filing" else "book a CA call-back"
            return f"Shall I {what}? Tap **Confirm** below."
        if tool == "check_eligibility":
            lines = [f"**{d['headline']}**", f"Tax payable: {_fmt(d['tax_payable'])}."]
            if d["refund_estimate"]:
                lines.append(f"Estimated refund: {_fmt(d['refund_estimate'])}.")
            if d["balance_due"]:
                lines.append(f"Tax still to pay: {_fmt(d['balance_due'])}.")
            lines.append(f"Form: {d['itr_form']} · Better regime: {d['recommended_regime']}.")
            lines.append(f"Suggested plan: {d['plan']['name']} at {_fmt(d['plan']['price_inr'])}.")
            if d["reasons"]:
                lines.append("Why: " + d["reasons"][0])
            return "\n".join(lines)
        if tool == "compare_regimes":
            return (f"New regime tax: {_fmt(d['new']['total_tax'])} · Old regime tax: {_fmt(d['old']['total_tax'])}. "
                    f"The **{d['recommended']} regime** is better for you" +
                    (f", saving {_fmt(d['saving'])}." if d["saving"] else " (both are the same)."))
        if tool == "explain_term":
            return d.get("explanation") or "I'm not sure about that term. A CA can explain it on a quick call."
        if tool == "list_my_filings":
            fl = d.get("filings", [])
            if not fl:
                return "You have no filings yet. Want me to start one? Just say \"start filing\"."
            return "Your filings:\n" + "\n".join(f"• {f['tax_year']} {f['itr_form']} – {f['status'].replace('_', ' ')}" for f in fl)
        if tool == "start_filing":
            return f"Done! Your filing is created ({d.get('plan_name', 'Nil return')}). Open Dashboard to pay and upload documents."
        if tool == "request_ca_help":
            return "Booked! A ZeroFile CA will call you within one working day."
        return "Done."


def get_llm(settings) -> LLM:
    if settings.anthropic_api_key:
        try:
            return AnthropicLLM(settings.anthropic_api_key, settings.llm_model)
        except Exception:  # package missing or bad config → still work
            return OfflineLLM()
    return OfflineLLM()
