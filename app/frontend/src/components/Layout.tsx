import { useEffect, useState, type ReactNode } from "react";
import { clearSession, getUser, STAFF_ROLES, type User } from "../lib/api";
import { Link, navigate } from "../lib/router";

// Address of the separate marketing site (landing-page folder). Set VITE_LANDING_URL in production.
export const LANDING_URL: string = import.meta.env.VITE_LANDING_URL || "http://localhost:5500";

export function useAuth(): User | null {
  const [user, setUser] = useState<User | null>(getUser());
  useEffect(() => {
    const on = () => setUser(getUser());
    window.addEventListener("zf-auth", on);
    return () => window.removeEventListener("zf-auth", on);
  }, []);
  return user;
}

export function Layout({ path, children }: { path: string; children: ReactNode }) {
  const user = useAuth();
  const isStaff = !!user && STAFF_ROLES.includes(user.role);
  const nav = (to: string, label: string) => (
    <Link to={to} className={path === to || (to !== "/" && path.startsWith(to)) ? "active" : ""}>{label}</Link>
  );
  return (
    <>
      <header className="header">
        <div className="container header-inner">
          <Link to="/"><img src="/zerofile-logo-horizontal.svg" alt="ZeroFile app home" /></Link>
          <nav className="nav" aria-label="Main">
            {nav("/check", "Nil Check")}
            {nav("/assistant", "Assistant")}
            {nav("/ca", "Talk to a CA")}
            {user && nav("/dashboard", "My filings")}
            {isStaff && nav("/staff", "Staff console")}
            {user ? (
              <a href="#/" onClick={(e) => { e.preventDefault(); clearSession(); navigate("/"); }}>Log out</a>
            ) : (
              <Link to="/login" className="btn btn-dark btn-sm">Log in</Link>
            )}
          </nav>
        </div>
      </header>
      <main>{children}</main>
      <footer className="footer">
        <div className="container footer-inner">
          <span>ZeroFile never asks for your income-tax password or OTP.</span>
          <span><a href={LANDING_URL}>zerofile.in</a> · © 2026 ZeroFile · Bipina · Srikanth · Sunil</span>
        </div>
      </footer>
    </>
  );
}

export function RequireLogin({ children }: { children: ReactNode }) {
  const user = useAuth();
  if (!user) {
    return (
      <div className="container page">
        <div className="card empty">
          <h2>Please log in</h2>
          <p>Log in with your mobile number to continue. It takes 30 seconds.</p>
          <Link to="/login" className="btn btn-primary">Log in with OTP</Link>
        </div>
      </div>
    );
  }
  return <>{children}</>;
}

export function Money({ label, value, green }: { label: string; value: string; green?: boolean }) {
  return (
    <div>
      <div className="muted small">{label}</div>
      <div className={`stat${green ? " green" : ""}`}>{value}</div>
    </div>
  );
}
