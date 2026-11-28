import { useCallback, useEffect, useState } from "react";
import { Money } from "../components/Layout";
import { api } from "../lib/api";
import { fmtDate, rupees, SHORT_STATUS, STATUS_FLOW, STATUS_LABELS, triageBadge, triageLabel } from "../lib/format";
import { Link } from "../lib/router";

const VISIBLE_STEPS = ["draft", "docs_pending", "in_preparation", "ca_review", "awaiting_approval", "filed", "e_verified", "closed"];

export default function FilingDetail({ id }: { id: string }) {
  const [f, setF] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  const load = useCallback(() => api(`/filings/${id}`).then(setF).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  async function act(fn: () => Promise<unknown>) {
    setBusy(true); setError("");
    try { await fn(); await load(); } catch (e: any) { setError(e.message); } finally { setBusy(false); }
  }
  const move = (status: string, n?: string) => act(() => api(`/filings/${id}/status`, { body: { status, note: n ?? null } }));
  const pay = () => act(async () => {
    const order = await api<{ id: string; provider: string }>("/payments/order", { body: { filing_id: id } });
    if (order.provider === "dev") await api(`/payments/${order.id}/dev-confirm`, { method: "POST" });
    else throw new Error("Razorpay checkout opens here once live keys are added (Phase 2).");
  });

  if (!f) return <div className="container page">{error ? <div className="alert alert-error">{error}</div> : <p className="muted">Loading…</p>}</div>;

  const c = f.computation || {};
  const idx = STATUS_FLOW.indexOf(f.status);
  const steps = VISIBLE_STEPS.filter((s) => s !== "ca_review" || f.triage !== "green" || f.status === "ca_review");

  return (
    <div className="container page">
      <Link to="/dashboard" className="small">← My filings</Link>
      <div className="row between" style={{ margin: "8px 0 20px" }}>
        <div>
          <h1 style={{ fontSize: "1.9rem", marginBottom: 4 }}>{f.itr_form} · {c.tax_year || f.tax_year}</h1>
          <div className="row">
            <span className={`badge ${triageBadge(f.triage)}`}>{triageLabel(f.triage)}</span>
            <span className="muted small">{f.plan_name} · {rupees(f.price_inr)}</span>
          </div>
        </div>
        <span className="badge badge-indigo" style={{ fontSize: ".9rem" }}>{STATUS_LABELS[f.status] ?? f.status}</span>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", alignItems: "start" }}>
        <div className="stack">
          <ActionPanel f={f} busy={busy} note={note} setNote={setNote} pay={pay} move={move} />
          <div className="card">
            <h3>Summary (estimate)</h3>
            <div className="grid grid-3" style={{ marginBottom: 12 }}>
              <Money label="Tax payable" value={rupees(c.tax_payable)} />
              <Money label="Refund" value={rupees(c.refund_estimate)} green />
              <Money label="Regime" value={c.recommended_regime === "old" ? "Old" : "New"} />
            </div>
            {c.headline && <p style={{ margin: 0 }}><strong>{c.headline}</strong></p>}
          </div>
        </div>

        <div className="card">
          <h3>Progress</h3>
          <ol className="timeline">
            {steps.map((s) => {
              const i = STATUS_FLOW.indexOf(s);
              const cls = s === f.status ? "current" : i < idx ? "done" : "";
              return <li key={s} className={cls}>{SHORT_STATUS[s]}</li>;
            })}
          </ol>
          <h3 style={{ marginTop: 8 }}>Activity</h3>
          {[...f.events].reverse().map((e: any, i: number) => (
            <div key={i} className="small" style={{ padding: "8px 0", borderTop: "1px solid var(--zf-line)" }}>
              <strong>{STATUS_LABELS[e.to_status] ?? e.to_status}</strong>
              <div className="muted">{fmtDate(e.created_at)} · {e.actor_role}{e.note ? ` · ${e.note}` : ""}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function ActionPanel({ f, busy, note, setNote, pay, move }: {
  f: any; busy: boolean; note: string; setNote: (s: string) => void; pay: () => void; move: (s: string, n?: string) => void;
}) {
  switch (f.status) {
    case "draft":
      return (
        <div className="card highlight">
          <h3>Pay to start</h3>
          <p className="muted">One payment, GST included. UPI, cards and net banking accepted.</p>
          <div className="row">
            <button className="btn btn-primary" disabled={busy} onClick={pay}>Pay {rupees(f.price_inr)}</button>
            <button className="btn btn-ghost" disabled={busy} onClick={() => move("cancelled")}>Cancel</button>
          </div>
        </div>
      );
    case "docs_pending":
      return (
        <div className="card highlight">
          <h3>Share your documents</h3>
          <p className="muted">Send these on WhatsApp or email to your ZeroFile expert. Online upload is coming soon.</p>
          <ul className="list">
            <li>Form 16 from your employer (if salaried)</li>
            <li>Bank interest certificate / FD TDS certificate</li>
            <li>AIS PDF (download it from the income-tax portal yourself; never share your password)</li>
            <li>Bank account number + IFSC for the refund</li>
          </ul>
          <button className="btn btn-primary" style={{ marginTop: 12 }} disabled={busy} onClick={() => move("in_preparation", "Customer shared documents")}>I've shared my documents</button>
        </div>
      );
    case "awaiting_approval":
      return (
        <div className="card highlight">
          <h3>Check & approve</h3>
          <p className="muted">Your expert has prepared the return. Check the summary below. We file only after you approve.</p>
          <div className="field">
            <label htmlFor="note">Anything to change? (optional)</label>
            <textarea id="note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
          </div>
          <div className="row">
            <button className="btn btn-primary" disabled={busy} onClick={() => move("ready_to_file", "Customer approved")}>Approve & file</button>
            <button className="btn btn-ghost" disabled={busy || !note} onClick={() => move("in_preparation", note)}>Ask for changes</button>
          </div>
        </div>
      );
    case "filed":
      return (
        <div className="card highlight">
          <h3>E-verify within 30 days</h3>
          <p className="muted">Your return is filed{f.acknowledgement_no ? ` (Ack. no. ${f.acknowledgement_no})` : ""}. Log in to incometax.gov.in yourself and e-verify with Aadhaar OTP or net banking. Never share that OTP with anyone.</p>
          <button className="btn btn-primary" disabled={busy} onClick={() => move("e_verified", "Customer e-verified")}>I've e-verified</button>
        </div>
      );
    case "closed":
    case "e_verified":
    case "refund_tracking":
      return <div className="card"><h3>All done</h3><p className="muted" style={{ margin: 0 }}>We'll keep tracking your refund and update you here and on WhatsApp.</p></div>;
    default:
      return <div className="card"><h3>We're on it</h3><p className="muted" style={{ margin: 0 }}>{STATUS_LABELS[f.status]}. You'll get a WhatsApp message when we need you.</p></div>;
  }
}
