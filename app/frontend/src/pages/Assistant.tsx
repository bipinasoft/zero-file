import { useEffect, useRef, useState } from "react";
import { useAuth } from "../components/Layout";
import { api } from "../lib/api";
import { richParts } from "../lib/format";
import { navigate } from "../lib/router";

type Msg = { role: "user" | "bot"; text: string; actions?: any[] };

const SUGGESTIONS = [
  "6 lakh salary, TDS 18,000. Do I need to file?",
  "9 lakh salary and 1.5 lakh 80C – old or new regime?",
  "What is AIS?",
  "I'm a delivery partner, earned 3 lakh, TDS 6,000",
  "Show my filings",
  "Talk to a CA",
];
const LANGS = ["English", "Hindi", "Telugu", "Odia", "Tamil", "Bengali", "Marathi", "Kannada"];

function Rich({ text }: { text: string }) {
  return <>{richParts(text).map((p, i) => (p.bold ? <strong key={i}>{p.text}</strong> : <span key={i}>{p.text}</span>))}</>;
}

export default function Assistant() {
  const user = useAuth();
  const [msgs, setMsgs] = useState<Msg[]>([{ role: "bot", text: "Hi! I'm the ZeroFile Assistant. Tell me your yearly income and any TDS cut, and I'll tell you if you need to file and how much refund you can get." }]);
  const [input, setInput] = useState("");
  const [conv, setConv] = useState<string | null>(null);
  const [lang, setLang] = useState(user?.language ?? "English");
  const [busy, setBusy] = useState(false);
  const [engine, setEngine] = useState("");
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight); }, [msgs]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setMsgs((m) => [...m, { role: "user", text }]);
    setInput(""); setBusy(true);
    try {
      const r = await api<any>("/agent/chat", { body: { message: text, conversation_id: conv, language: lang } });
      setConv(r.conversation_id); setEngine(r.engine);
      setMsgs((m) => [...m, { role: "bot", text: r.reply, actions: r.pending_actions }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "bot", text: `Sorry, something went wrong: ${e.message}` }]);
    } finally { setBusy(false); }
  }

  async function confirm(action: any, idx: number) {
    setBusy(true);
    try {
      const out = await api<any>("/agent/confirm", { body: { action } });
      setMsgs((m) => m.map((x, i) => (i === idx ? { ...x, actions: [] } : x)));
      if (action.tool === "start_filing" && out.id) {
        setMsgs((m) => [...m, { role: "bot", text: `Your filing is created (${out.plan_name}, ₹${out.price_inr}). Opening it now…` }]);
        setTimeout(() => navigate(`/filing/${out.id}`), 900);
      } else {
        setMsgs((m) => [...m, { role: "bot", text: "Booked! A ZeroFile CA will call you within one working day." }]);
      }
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "bot", text: e.status === 401 ? "Please log in first, then tap Confirm again." : e.message }]);
    } finally { setBusy(false); }
  }

  return (
    <div className="container page" style={{ maxWidth: 820 }}>
      <div className="row between" style={{ marginBottom: 16 }}>
        <div className="row">
          <img src="/zerofile-mark.svg" alt="" width={40} height={40} />
          <div>
            <h1 style={{ fontSize: "1.6rem", margin: 0 }}>ZeroFile Assistant</h1>
            <div className="muted small">Answers come from our tax rules engine. {engine === "offline" && "(Offline mode: add an API key for full AI.)"}</div>
          </div>
        </div>
        <label className="small" style={{ margin: 0 }}>
          <span className="muted">Language </span>
          <select value={lang} onChange={(e) => setLang(e.target.value)} style={{ width: "auto", minHeight: 36 }}>
            {LANGS.map((l) => <option key={l}>{l}</option>)}
          </select>
        </label>
      </div>
      <div className="card chat">
        <div className="chat-log" ref={logRef} aria-live="polite">
          {msgs.map((m, i) => (
            <div key={i} className={`bubble ${m.role}`}>
              <Rich text={m.text} />
              {m.actions && m.actions.length > 0 && (
                <div className="row" style={{ marginTop: 10 }}>
                  {m.actions.map((a, j) => (
                    <button key={j} className="btn btn-primary btn-sm" disabled={busy} onClick={() => confirm(a, i)}>
                      Confirm: {a.tool === "start_filing" ? "start filing" : "book CA call"}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
          {busy && <div className="bubble bot muted">Thinking…</div>}
        </div>
        {msgs.length <= 2 && (
          <div className="chips" style={{ marginTop: 12 }}>
            {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}
          </div>
        )}
        <form className="chat-input" onSubmit={(e) => { e.preventDefault(); send(input); }}>
          <label htmlFor="chat" style={{ position: "absolute", left: -9999 }}>Message</label>
          <input id="chat" type="text" value={input} placeholder="Type your question…" onChange={(e) => setInput(e.target.value)} />
          <button className="btn btn-dark" disabled={busy || !input.trim()}>Send</button>
        </form>
      </div>
      <p className="muted small" style={{ marginTop: 12 }}>Never share your income-tax password, OTP or Aadhaar number in chat.</p>
    </div>
  );
}
