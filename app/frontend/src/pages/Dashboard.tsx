import { useEffect, useState } from "react";
import { useAuth } from "../components/Layout";
import { api } from "../lib/api";
import { fmtDate, progress, rupees, STATUS_LABELS, triageBadge, triageLabel } from "../lib/format";
import { Link } from "../lib/router";

export default function Dashboard() {
  const user = useAuth();
  const [filings, setFilings] = useState<any[] | null>(null);
  const [requests, setRequests] = useState<any[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<any[]>("/filings").then(setFilings).catch((e) => setError(e.message));
    api<any[]>("/ca-requests").then(setRequests).catch(() => {});
  }, []);

  return (
    <div className="container page">
      <div className="row between" style={{ marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: "2rem" }}>Hello{user?.name ? `, ${user.name}` : ""}</h1>
          <p className="muted" style={{ margin: 0 }}>Here's where your returns stand.</p>
        </div>
        <div className="row">
          <Link to="/check" className="btn btn-primary">New filing</Link>
          <Link to="/assistant" className="btn btn-ghost">Ask the assistant</Link>
        </div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      {filings === null ? <p className="muted">Loading…</p> : filings.length === 0 ? (
        <div className="card empty">
          <h3>No filings yet</h3>
          <p>Start with the free Nil Check. It tells you if you need to file and what it costs.</p>
          <Link to="/check" className="btn btn-primary">Start Nil Check</Link>
        </div>
      ) : (
        <div className="grid grid-2">
          {filings.map((f) => (
            <Link key={f.id} to={`/filing/${f.id}`} className="card card-link">
              <div className="row between">
                <strong>{f.itr_form} · {f.tax_year === "2025-26" ? "FY 2025-26" : `Tax Year ${f.tax_year}`}</strong>
                <span className={`badge ${triageBadge(f.triage)}`}>{triageLabel(f.triage)}</span>
              </div>
              <div className="muted small" style={{ margin: "6px 0 14px" }}>{f.plan_name} · {rupees(f.price_inr)} · created {fmtDate(f.created_at)}</div>
              <div className="progress" aria-hidden="true"><div style={{ width: `${progress(f.status)}%` }} /></div>
              <div className="row between" style={{ marginTop: 10 }}>
                <span>{STATUS_LABELS[f.status] ?? f.status}</span>
                {f.refund_estimate > 0 && <span className="badge badge-green">Refund ~{rupees(f.refund_estimate)}</span>}
              </div>
            </Link>
          ))}
        </div>
      )}

      {requests.length > 0 && (
        <div className="card" style={{ marginTop: 24 }}>
          <h3>Your CA requests</h3>
          {requests.map((r) => (
            <div key={r.id} className="row between" style={{ padding: "10px 0", borderTop: "1px solid var(--zf-line)" }}>
              <span>{r.topic}{r.preferred_time ? ` · ${r.preferred_time}` : ""}</span>
              <span className="badge badge-indigo">{r.status}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
