import { Fragment, useCallback, useEffect, useState } from "react";
import { useAuth } from "../components/Layout";
import { api, STAFF_ROLES } from "../lib/api";
import { fmtDate, rupees, STATUS_LABELS, triageBadge, triageLabel } from "../lib/format";

// Must match STAFF_MOVES in backend/app/services.py
const NEXT: Record<string, string[]> = {
  docs_pending: ["in_preparation"],
  in_preparation: ["ca_review", "awaiting_approval"],
  ca_review: ["awaiting_approval", "in_preparation"],
  ready_to_file: ["filed"],
  filed: ["e_verified"],
  e_verified: ["refund_tracking", "closed"],
  refund_tracking: ["closed"],
};
const FILTERS = ["", "docs_pending", "in_preparation", "ca_review", "awaiting_approval", "ready_to_file", "filed"];

export default function Staff() {
  const user = useAuth();
  const [tab, setTab] = useState<"queue" | "ca">("queue");
  const [filter, setFilter] = useState("");
  const [rows, setRows] = useState<any[]>([]);
  const [caRows, setCaRows] = useState<any[]>([]);
  const [sel, setSel] = useState<any>(null);
  const [note, setNote] = useState("");
  const [ack, setAck] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<any[]>(`/staff/queue${filter ? `?status=${filter}` : ""}`).then(setRows).catch((e) => setError(e.message));
    api<any[]>("/staff/ca-requests").then(setCaRows).catch(() => {});
  }, [filter]);
  useEffect(() => { load(); }, [load]);

  if (!user || !STAFF_ROLES.includes(user.role)) return <div className="container page"><div className="card empty">Staff only.</div></div>;

  async function open(id: string) {
    setError(""); setNote(""); setAck("");
    try { setSel(await api(`/staff/filings/${id}`)); } catch (e: any) { setError(e.message); }
  }
  async function act(path: string, body?: unknown) {
    setError("");
    try { await api(path, { method: "POST", body }); await open(sel.id); load(); } catch (e: any) { setError(e.message); }
  }
  async function caStatus(id: string, status: string) {
    try { await api(`/staff/ca-requests/${id}/status`, { body: { status } }); load(); } catch (e: any) { setError(e.message); }
  }

  const c = sel?.computation || {};
  return (
    <div className="container page">
      <div className="row between">
        <h1 style={{ fontSize: "1.8rem" }}>Staff console</h1>
        <span className="badge badge-indigo">{user.name || user.phone} · {user.role.toUpperCase()}</span>
      </div>
      <div className="tabs" role="tablist">
        <button className={tab === "queue" ? "on" : ""} onClick={() => setTab("queue")}>Filing queue ({rows.length})</button>
        <button className={tab === "ca" ? "on" : ""} onClick={() => setTab("ca")}>CA call-backs ({caRows.length})</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      {tab === "queue" && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", alignItems: "start" }}>
          <div className="card tight">
            <div className="row" style={{ marginBottom: 12 }}>
              <label htmlFor="flt" style={{ margin: 0 }}>Status</label>
              <select id="flt" value={filter} onChange={(e) => setFilter(e.target.value)} style={{ width: "auto" }}>
                {FILTERS.map((f) => <option key={f} value={f}>{f ? STATUS_LABELS[f] : "All open"}</option>)}
              </select>
            </div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Customer</th><th>Form</th><th>Case</th><th>Status</th></tr></thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.id} className={`clickable${sel?.id === r.id ? " selected" : ""}`} onClick={() => open(r.id)}>
                      <td>{r.customer_name || "—"}<br /><span className="muted small">{r.customer_phone}</span></td>
                      <td>{r.itr_form}</td>
                      <td><span className={`badge ${triageBadge(r.triage)}`}>{triageLabel(r.triage)}</span></td>
                      <td className="small">{STATUS_LABELS[r.status]}</td>
                    </tr>
                  ))}
                  {rows.length === 0 && <tr><td colSpan={4} className="empty">Queue is empty</td></tr>}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            {!sel ? <p className="muted">Select a filing to work on it.</p> : (
              <>
                <div className="row between">
                  <h3 style={{ margin: 0 }}>{sel.itr_form} · {sel.plan_name}</h3>
                  <span className={`badge ${triageBadge(sel.triage)}`}>{triageLabel(sel.triage)}</span>
                </div>
                <p className="muted small">{STATUS_LABELS[sel.status]} · {rupees(sel.price_inr)} · {fmtDate(sel.created_at)}</p>
                <div className="kv" style={{ marginBottom: 12 }}>
                  <div>Verdict</div><div>{String(c.verdict || "").replace(/_/g, " ")}</div>
                  <div>Tax payable</div><div>{rupees(c.tax_payable)}</div>
                  <div>Refund estimate</div><div>{rupees(c.refund_estimate)}</div>
                  <div>Regime</div><div>{c.recommended_regime}</div>
                  {Object.entries(sel.inputs || {}).filter(([, v]) => (typeof v === "number" && v > 0) || v === true).map(([k, v]) => (
                    <Fragment key={k}><div className="muted">{k.replace(/_/g, " ")}</div><div>{typeof v === "number" && k !== "age" ? rupees(v) : String(v)}</div></Fragment>
                  ))}
                </div>
                {c.flags?.length > 0 && <div className="alert alert-info">{c.flags.join(" ")}</div>}
                <div className="field">
                  <label htmlFor="snote">Note (visible in the timeline)</label>
                  <textarea id="snote" rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
                </div>
                {sel.status === "ready_to_file" && (
                  <div className="field">
                    <label htmlFor="ack">ITR acknowledgement number</label>
                    <input id="ack" type="text" value={ack} onChange={(e) => setAck(e.target.value)} />
                  </div>
                )}
                <div className="row">
                  <button className="btn btn-ghost btn-sm" onClick={() => act(`/staff/filings/${sel.id}/assign`)}>Assign to me</button>
                  {(NEXT[sel.status] || []).map((s) => (
                    <button key={s} className="btn btn-dark btn-sm"
                      onClick={() => act(`/staff/filings/${sel.id}/status`, { status: s, note: note || null, acknowledgement_no: ack || null })}>
                      → {STATUS_LABELS[s]}
                    </button>
                  ))}
                </div>
                <h3 style={{ marginTop: 20 }}>Timeline</h3>
                {[...sel.events].reverse().map((e: any, i: number) => (
                  <div key={i} className="small" style={{ padding: "6px 0", borderTop: "1px solid var(--zf-line)" }}>
                    <strong>{STATUS_LABELS[e.to_status]}</strong> <span className="muted">· {fmtDate(e.created_at)} · {e.actor_role}{e.note ? ` · ${e.note}` : ""}</span>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      {tab === "ca" && (
        <div className="card tight table-wrap">
          <table>
            <thead><tr><th>Customer</th><th>Topic</th><th>When</th><th>Language</th><th>Status</th><th></th></tr></thead>
            <tbody>
              {caRows.map((r) => (
                <tr key={r.id}>
                  <td>{r.customer_name || "—"}<br /><span className="muted small">{r.customer_phone}</span></td>
                  <td>{r.topic}{r.note && <div className="muted small" style={{ whiteSpace: "normal", maxWidth: 280 }}>{r.note}</div>}</td>
                  <td className="small">{r.preferred_time}</td>
                  <td>{r.language}</td>
                  <td><span className="badge badge-indigo">{r.status}</span></td>
                  <td className="row">
                    <button className="btn btn-ghost btn-sm" onClick={() => caStatus(r.id, "scheduled")}>Scheduled</button>
                    <button className="btn btn-primary btn-sm" onClick={() => caStatus(r.id, "done")}>Done</button>
                  </td>
                </tr>
              ))}
              {caRows.length === 0 && <tr><td colSpan={6} className="empty">No open call-backs</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
