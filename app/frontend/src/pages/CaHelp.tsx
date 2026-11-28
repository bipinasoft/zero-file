import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmtDate } from "../lib/format";

const SLOTS = ["Today evening (6–8 pm)", "Tomorrow morning (9–11 am)", "Tomorrow evening (6–8 pm)", "This weekend"];

export default function CaHelp() {
  const [topics, setTopics] = useState<string[]>([]);
  const [topic, setTopic] = useState("");
  const [note, setNote] = useState("");
  const [slot, setSlot] = useState(SLOTS[0]);
  const [mine, setMine] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () => api<any[]>("/ca-requests").then(setMine).catch(() => {});
  useEffect(() => {
    api<string[]>("/ca-requests/topics").then((t) => { setTopics(t); setTopic(t[0]); }).catch(() => {});
    load();
  }, []);

  async function submit() {
    setError(""); setMsg("");
    try {
      await api("/ca-requests", { body: { topic, note: note || null, preferred_time: slot } });
      setMsg("Booked! A ZeroFile CA will call you in your chosen slot.");
      setNote("");
      load();
    } catch (e: any) { setError(e.message); }
  }

  return (
    <div className="container page grid grid-2" style={{ alignItems: "start" }}>
      <div className="card">
        <span className="badge badge-amber">Chartered Accountant</span>
        <h1 style={{ fontSize: "1.9rem", marginTop: 10 }}>Talk to a CA</h1>
        <p className="muted">For anything beyond a simple nil return: capital gains, notices, regime choice, freelance income. Calls are in your language.</p>
        {msg && <div className="alert alert-ok">{msg}</div>}
        {error && <div className="alert alert-error">{error}</div>}
        <div className="field">
          <label htmlFor="topic">What do you need help with?</label>
          <select id="topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
            {topics.map((t) => <option key={t}>{t}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="slot">When should we call?</label>
          <select id="slot" value={slot} onChange={(e) => setSlot(e.target.value)}>
            {SLOTS.map((s) => <option key={s}>{s}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="note">Tell us a little (optional)</label>
          <textarea id="note" rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. I sold some mutual funds this year" />
          <div className="hint">Please don't write PAN, Aadhaar or passwords here.</div>
        </div>
        <button className="btn btn-saffron" onClick={submit} disabled={!topic}>Book a call-back</button>
      </div>
      <div className="card">
        <h3>How CA help works</h3>
        <ul className="list">
          <li>A qualified CA reviews your case and calls you back</li>
          <li>The CA's fee is fixed and already included in your plan (Expert ₹499 / ITR-4 ₹999)</li>
          <li>The CA signs off before anything is filed</li>
        </ul>
        <h3 style={{ marginTop: 20 }}>Your requests</h3>
        {mine.length === 0 ? <p className="muted">None yet.</p> : mine.map((r) => (
          <div key={r.id} className="row between small" style={{ padding: "8px 0", borderTop: "1px solid var(--zf-line)" }}>
            <span>{r.topic}<br /><span className="muted">{fmtDate(r.created_at)} · {r.preferred_time}</span></span>
            <span className="badge badge-indigo">{r.status}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
