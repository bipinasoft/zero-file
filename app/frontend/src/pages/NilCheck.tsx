import { useState, type ReactNode } from "react";
import { Money, useAuth } from "../components/Layout";
import { api } from "../lib/api";
import { rupees, triageBadge, triageLabel } from "../lib/format";
import { navigate } from "../lib/router";

type Inputs = Record<string, number | boolean | string>;

const INITIAL: Inputs = {
  tax_year: "2025-26", age: 30, resident: true, salary_income: 0, interest_income: 0, business_income: 0,
  is_presumptive_business: false, other_income: 0, capital_gains: 0, tds_paid: 0, deductions_80c: 0,
  foreign_travel_spend: 0, electricity_spend: 0, current_account_deposits: 0, has_foreign_assets: false,
  needs_income_proof: false, multiple_form16: false, has_notice: false,
};

export const PENDING_KEY = "zf_pending_filing";

export async function createFiling(inputs: Inputs): Promise<string> {
  const f = await api<{ id: string }>("/filings", { body: { tax_year: inputs.tax_year, inputs } });
  return f.id;
}

function RupeeField({ label, hint, value, onChange }: { label: string; hint?: string; value: number; onChange: (v: number) => void }) {
  const id = label.replace(/\W+/g, "-").toLowerCase();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="rupee">
        <span>₹</span>
        <input id={id} type="number" min={0} inputMode="numeric" value={value || ""} placeholder="0"
          onChange={(e) => onChange(Number(e.target.value || 0))} />
      </div>
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

function Check({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="check">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>{children}</span>
    </label>
  );
}

export default function NilCheck() {
  const user = useAuth();
  const [step, setStep] = useState(1);
  const [v, setV] = useState<Inputs>(INITIAL);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (val: number | boolean | string) => setV((p) => ({ ...p, [k]: val }));
  const n = (k: string) => Number(v[k] || 0);
  const b = (k: string) => Boolean(v[k]);

  async function run() {
    setBusy(true); setError("");
    try {
      setResult(await api("/nil-check", { body: v }));
      setStep(4);
    } catch (e: any) { setError(e.message); } finally { setBusy(false); }
  }

  async function startFiling() {
    if (!user) {
      sessionStorage.setItem(PENDING_KEY, JSON.stringify(v));
      navigate("/login");
      return;
    }
    setBusy(true);
    try { navigate(`/filing/${await createFiling(v)}`); } catch (e: any) { setError(e.message); setBusy(false); }
  }

  return (
    <div className="container page" style={{ maxWidth: 760 }}>
      <h1 style={{ fontSize: "2rem" }}>Free Nil Check</h1>
      <p className="muted">Takes 2 minutes. No login needed. We don't ask for PAN, Aadhaar or passwords.</p>
      <div className="steps" aria-hidden="true">{[1, 2, 3, 4].map((s) => <div key={s} className={s <= step ? "on" : ""} />)}</div>
      {error && <div className="alert alert-error">{error}</div>}

      {step === 1 && (
        <div className="card">
          <h3>About you</h3>
          <div className="grid grid-2">
            <div className="field">
              <label htmlFor="age">Your age</label>
              <input id="age" type="number" min={16} max={110} value={n("age")} onChange={(e) => set("age")(Number(e.target.value))} />
            </div>
            <div className="field">
              <label htmlFor="year">Which year's income?</label>
              <select id="year" value={String(v.tax_year)} onChange={(e) => set("tax_year")(e.target.value)}>
                <option value="2025-26">April 2025 – March 2026 (file by 31 Dec 2026, belated)</option>
                <option value="2026-27">April 2026 – March 2027 (file in 2027, provisional rules)</option>
              </select>
            </div>
          </div>
          <Check checked={b("resident")} onChange={set("resident")}>I lived in India for most of the year (resident)</Check>
          <button className="btn btn-primary" onClick={() => setStep(2)}>Next</button>
        </div>
      )}

      {step === 2 && (
        <div className="card">
          <h3>Your income for the year</h3>
          <p className="muted small">Rough numbers are fine. Leave blank what doesn't apply.</p>
          <div className="grid grid-2">
            <RupeeField label="Salary or pension (yearly, before tax)" value={n("salary_income")} onChange={set("salary_income")} hint="Gross salary on Form 16" />
            <RupeeField label="Bank / FD interest" value={n("interest_income")} onChange={set("interest_income")} />
            <RupeeField label="Freelance / gig / small business profit" value={n("business_income")} onChange={set("business_income")} />
            <RupeeField label="Other income" value={n("other_income")} onChange={set("other_income")} hint="Rent, dividends, etc." />
            <RupeeField label="TDS already cut" value={n("tds_paid")} onChange={set("tds_paid")} hint="From Form 16 / 26AS / bank certificate" />
            <RupeeField label="Profit from selling shares / property" value={n("capital_gains")} onChange={set("capital_gains")} />
          </div>
          {n("business_income") > 0 && (
            <Check checked={b("is_presumptive_business")} onChange={set("is_presumptive_business")}>
              My business income is presumptive (small shop, freelancer, delivery or driver, with no full accounts)
            </Check>
          )}
          <RupeeField label="Tax-saving investments (80C: PPF, ELSS, LIC)" value={n("deductions_80c")} onChange={set("deductions_80c")} hint="Only matters for the old regime" />
          <div className="row">
            <button className="btn btn-ghost" onClick={() => setStep(1)}>Back</button>
            <button className="btn btn-primary" onClick={() => setStep(3)}>Next</button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="card">
          <h3>A few quick checks</h3>
          <p className="muted small">Some of these make filing compulsory even when income is low.</p>
          <Check checked={n("foreign_travel_spend") > 200000} onChange={(c) => set("foreign_travel_spend")(c ? 200001 : 0)}>I spent more than ₹2 lakh on foreign travel</Check>
          <Check checked={n("electricity_spend") > 100000} onChange={(c) => set("electricity_spend")(c ? 100001 : 0)}>My electricity bills were more than ₹1 lakh this year</Check>
          <Check checked={n("current_account_deposits") > 10000000} onChange={(c) => set("current_account_deposits")(c ? 10000001 : 0)}>I deposited more than ₹1 crore in current account(s)</Check>
          <Check checked={b("has_foreign_assets")} onChange={set("has_foreign_assets")}>I have assets or a bank account outside India</Check>
          <Check checked={b("multiple_form16")} onChange={set("multiple_form16")}>I changed jobs (more than one Form 16)</Check>
          <Check checked={b("needs_income_proof")} onChange={set("needs_income_proof")}>I need an ITR for a loan, credit card or visa</Check>
          <Check checked={b("has_notice")} onChange={set("has_notice")}>I received a notice from the tax department</Check>
          <div className="row">
            <button className="btn btn-ghost" onClick={() => setStep(2)}>Back</button>
            <button className="btn btn-primary" onClick={run} disabled={busy}>{busy ? "Checking…" : "See my result"}</button>
          </div>
        </div>
      )}

      {step === 4 && result && (
        <>
          <ResultCard r={result} />
          <div className="card highlight" style={{ marginTop: 16 }}>
            <div className="row between">
              <div>
                <span className={`badge ${triageBadge(result.triage)}`}>{triageLabel(result.triage)}</span>
                <h3 style={{ marginTop: 8 }}>{result.plan.name}</h3>
                <ul className="list">{result.plan.includes.map((x: string) => <li key={x}>{x}</li>)}</ul>
              </div>
              <div style={{ textAlign: "right" }}>
                <div className="price">{rupees(result.plan.price_inr)}</div>
                <div className="muted small">GST included</div>
              </div>
            </div>
            <div className="row" style={{ marginTop: 16 }}>
              <button className="btn btn-primary" onClick={startFiling} disabled={busy}>Start my filing</button>
              <button className="btn btn-ghost" onClick={() => navigate("/ca")}>Talk to a CA first</button>
              <button className="btn btn-ghost" onClick={() => { setStep(1); setResult(null); }}>Start over</button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export function ResultCard({ r }: { r: any }) {
  const cmp = r.regime_comparison;
  return (
    <div className="card">
      <div className={`verdict ${r.verdict}`}>
        <h2 style={{ margin: 0 }}>{r.headline}</h2>
        <div className="muted small">{r.tax_year} · {r.assessment_year}</div>
      </div>
      <div className="grid grid-3" style={{ marginBottom: 16 }}>
        <Money label="Tax payable" value={rupees(r.tax_payable)} />
        <Money label="Estimated refund" value={rupees(r.refund_estimate)} green />
        <Money label="Form" value={r.itr_form} />
      </div>
      <h3>Why</h3>
      <ul className="list">{r.reasons.map((x: string) => <li key={x}>{x}</li>)}</ul>
      {cmp && (
        <div style={{ marginTop: 16 }}>
          <h3>New vs old regime</h3>
          <div className="kv">
            <div>New regime tax</div><div>{rupees(cmp.new.total_tax)}</div>
            <div>Old regime tax</div><div>{rupees(cmp.old.total_tax)}</div>
            <div>Better for you</div><div style={{ color: "var(--zf-green-deep)" }}>{cmp.recommended === "new" ? "New regime" : "Old regime"}</div>
          </div>
        </div>
      )}
      {r.flags?.length > 0 && <div className="alert alert-info" style={{ marginTop: 16 }}>{r.flags.join(" ")}</div>}
      <p className="muted small" style={{ marginTop: 16, marginBottom: 0 }}>{r.disclaimer}</p>
    </div>
  );
}
