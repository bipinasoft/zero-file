"""Agent tests using the offline LLM and a fake LLM. No internet needed."""
from app.agent import OfflineLLM, ZeroFileAgent
from app.agent.llm import LLM, LLMResponse, parse_income_facts
from app.pii import asks_for_secret, mask_text


class FakeServices:
    def __init__(self):
        self.filings, self.ca = [], []

    def list_filings(self, user_id):
        return self.filings

    def start_filing(self, user_id, plan, tax_year, inputs):
        f = {"id": "f1", "tax_year": tax_year, "itr_form": "ITR-1", "status": "draft", "plan_name": "Nil / Refund Return"}
        self.filings.append(f)
        return f

    def request_ca_help(self, user_id, topic, note):
        self.ca.append(topic)
        return {"id": "c1", "status": "requested"}


def test_parse_income_facts():
    f = parse_income_facts("I earn 6 lakh salary, TDS 18,000 cut, age 34")
    assert f == {"salary_income": 600000.0, "tds_paid": 18000.0, "age": 34}


def test_offline_agent_eligibility_answer_uses_engine_numbers():
    agent = ZeroFileAgent(OfflineLLM())
    r = agent.chat("6 lakh salary, TDS 18000")
    assert "₹18,000" in r.reply           # refund comes from the rules engine
    assert "ITR-1" in r.reply
    assert r.tool_calls[0]["name"] == "check_eligibility"


def test_actions_need_confirmation_then_run():
    svc = FakeServices()
    agent = ZeroFileAgent(OfflineLLM(), svc)
    r = agent.chat("please start my filing", user_id="u1")
    assert r.pending_actions and r.pending_actions[0]["tool"] == "start_filing"
    assert svc.filings == []              # nothing created before confirming
    out = agent.confirm(r.pending_actions[0], "u1")
    assert out["status"] == "draft" and len(svc.filings) == 1


def test_actions_require_login():
    r = ZeroFileAgent(OfflineLLM(), FakeServices()).chat("talk to a CA")
    assert "log in" in r.reply.lower()


def test_password_is_never_requested():
    class BadLLM(LLM):
        def complete(self, system, messages, tools):
            return LLMResponse(content=[{"type": "text", "text": "Please share your e-filing password so I can log in."}])
    r = ZeroFileAgent(BadLLM()).chat("help me file")
    assert "never asks for your income-tax password" in r.reply


def test_pii_is_masked_before_llm():
    seen = {}

    class SpyLLM(LLM):
        def complete(self, system, messages, tools):
            seen["msg"] = messages[-1]["content"]
            return LLMResponse(content=[{"type": "text", "text": "ok"}])
    ZeroFileAgent(SpyLLM()).chat("My PAN is ABCDE1234F and Aadhaar 1234 5678 9012, phone 9876543210")
    assert "ABCDE1234F" not in seen["msg"] and "ABCDE****F" in seen["msg"]
    assert "XXXX-XXXX-9012" in seen["msg"]
    assert "98XXXXXX10" in seen["msg"]


def test_tool_use_loop_with_fake_claude():
    """Simulates Claude: first asks for a tool, then answers using the result."""
    class FakeClaude(LLM):
        def __init__(self):
            self.turn = 0

        def complete(self, system, messages, tools):
            self.turn += 1
            if self.turn == 1:
                return LLMResponse(
                    content=[{"type": "tool_use", "id": "t1", "name": "compare_regimes",
                              "input": {"salary_income": 900000, "deductions_80c": 150000}}],
                    tool_calls=[{"id": "t1", "name": "compare_regimes",
                                 "input": {"salary_income": 900000, "deductions_80c": 150000}}])
            assert messages[-1]["content"][0]["type"] == "tool_result"
            return LLMResponse(content=[{"type": "text", "text": "New regime is better."}])
    r = ZeroFileAgent(FakeClaude()).chat("old or new?")
    assert r.reply == "New regime is better."
    assert r.tool_calls[0]["name"] == "compare_regimes"


def test_helpers():
    assert asks_for_secret("Kindly enter the OTP you received")
    assert not asks_for_secret("We never ask for your password.")
    assert mask_text("abcde1234f") == "ABCDE****F"
