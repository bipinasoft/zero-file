import { useState } from "react";
import { api, saveSession, STAFF_ROLES, type User } from "../lib/api";
import { navigate } from "../lib/router";
import { createFiling, PENDING_KEY } from "./NilCheck";

type Stage = "phone" | "otp" | "consent";

export default function Login() {
  const [stage, setStage] = useState<Stage>("phone");
  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [devCode, setDevCode] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [consent, setConsent] = useState({ tax_filing: true, refund_tracking: true, ca_sharing: true, marketing: false });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function go(fn: () => Promise<void>) {
    setBusy(true); setError("");
    try { await fn(); } catch (e: any) { setError(e.message); } finally { setBusy(false); }
  }

  const sendOtp = () => go(async () => {
    const r = await api<{ dev_code?: string }>("/auth/otp/request", { body: { phone } });
    setDevCode(r.dev_code ?? "");
    setStage("otp");
  });

  const verify = () => go(async () => {
    const r = await api<{ access_token: string; user: User; needs_consent: boolean }>("/auth/otp/verify", { body: { phone, code, name: name || null } });
    saveSession(r.access_token, r.user);
    setUser(r.user);
    if (r.needs_consent && !STAFF_ROLES.includes(r.user.role)) setStage("consent");
    else await finish(r.user);
  });

  const saveConsent = () => go(async () => {
    const purposes = Object.entries(consent).filter(([, on]) => on).map(([k]) => k);
    await api("/auth/consent", { body: { purposes, version: "v1" } });
    await finish(user!);
  });

  async function finish(u: User) {
    if (STAFF_ROLES.includes(u.role)) return navigate("/staff");
    const pending = sessionStorage.getItem(PENDING_KEY);
    if (pending) {
      sessionStorage.removeItem(PENDING_KEY);
      return navigate(`/filing/${await createFiling(JSON.parse(pending))}`);
    }
    navigate("/dashboard");
  }

  return (
    <div className="container page" style={{ maxWidth: 460 }}>
      <div className="card">
        <img src="/zerofile-mark.svg" alt="" width={48} height={48} />
        {error && <div className="alert alert-error" style={{ marginTop: 16 }}>{error}</div>}

        {stage === "phone" && (
          <>
            <h2 style={{ marginTop: 12 }}>Log in or sign up</h2>
            <p className="muted">We'll send a one-time code to your mobile.</p>
            <div className="field">
              <label htmlFor="phone">Mobile number</label>
              <input id="phone" type="tel" inputMode="numeric" maxLength={10} placeholder="98765 43210" value={phone}
                onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))} />
            </div>
            <div className="field">
              <label htmlFor="name">Your name (optional)</label>
              <input id="name" type="text" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <button className="btn btn-primary btn-block" disabled={busy || phone.length !== 10} onClick={sendOtp}>Send OTP</button>
            <p className="hint" style={{ marginTop: 12 }}>Demo staff logins: 9000000001 (CA), 9000000002 (Preparer).</p>
          </>
        )}

        {stage === "otp" && (
          <>
            <h2 style={{ marginTop: 12 }}>Enter the code</h2>
            <p className="muted">Sent to {phone}. <a href="#/login" onClick={(e) => { e.preventDefault(); setStage("phone"); }}>Change</a></p>
            {devCode && <div className="alert alert-info">Development mode: your code is <strong>{devCode}</strong></div>}
            <div className="field">
              <label htmlFor="otp">6-digit code</label>
              <input id="otp" type="text" inputMode="numeric" maxLength={6} value={code} autoFocus
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} />
            </div>
            <button className="btn btn-primary btn-block" disabled={busy || code.length !== 6} onClick={verify}>Verify & continue</button>
          </>
        )}

        {stage === "consent" && (
          <>
            <h2 style={{ marginTop: 12 }}>Your data, your choice</h2>
            <p className="muted small">Under India's data protection law (DPDP Act) we ask before using your data. You can change this any time.</p>
            {([
              ["tax_filing", "Use my details to prepare and file my income-tax return (required)", true],
              ["refund_tracking", "Track my refund and remind me about e-verification (required)", true],
              ["ca_sharing", "Share my case with a ZeroFile CA when review is needed", false],
              ["marketing", "Send me tax tips and offers on WhatsApp", false],
            ] as const).map(([key, text, required]) => (
              <label className="check" key={key}>
                <input type="checkbox" checked={consent[key]} disabled={required}
                  onChange={(e) => setConsent((c) => ({ ...c, [key]: e.target.checked }))} />
                <span>{text}</span>
              </label>
            ))}
            <button className="btn btn-primary btn-block" disabled={busy} onClick={saveConsent}>Agree & continue</button>
          </>
        )}
      </div>
    </div>
  );
}
