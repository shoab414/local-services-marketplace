import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth, useLang } from "../context.jsx";
import PasswordInput from "../components/PasswordInput.jsx";

export default function Register() {
  const { t } = useLang();
  const { loginWith } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [role, setRole] = useState(params.get("role") === "vendor" ? "vendor" : "customer");
  const [form, setForm] = useState({ full_name: "", phone: "", email: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    if (form.password !== form.confirm) return setError(t("err.passwordsMatch"));
    setBusy(true);
    setError("");
    try {
      const data = await api("/api/auth/register", {
        auth: false,
        body: {
          full_name: form.full_name.trim(),
          phone: form.phone.trim(),
          email: form.email.trim() || null,
          password: form.password,
          role,
        },
      });
      loginWith(data);
      navigate(role === "vendor" ? "/vendor-register" : "/dashboard", { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1 className="auth-page-title">{t("auth.register.title")}</h1>
        <p className="auth-page-sub">{t("auth.register.sub")}</p>
        <div className="role-switch" role="group" aria-label="Account type">
          <button type="button" aria-pressed={role === "customer"} onClick={() => setRole("customer")}>{t("auth.role.customer")}</button>
          <button type="button" aria-pressed={role === "vendor"} onClick={() => setRole("vendor")}>{t("auth.role.vendor")}</button>
        </div>
        {error && <div className="alert-ss error">{error}</div>}
        <form className="form-ss" onSubmit={submit}>
          <div className="field">
            <label htmlFor="reg-name">{t("auth.name")}</label>
            <input id="reg-name" className="form-control" required minLength={2} maxLength={120} autoComplete="name" value={form.full_name} onChange={set("full_name")} />
          </div>
          <div className="field">
            <label htmlFor="reg-phone">{t("auth.phone")}</label>
            <input id="reg-phone" className="form-control" inputMode="tel" autoComplete="tel" required value={form.phone} onChange={set("phone")} />
            <div className="field-help">{t("auth.phone.help")}</div>
          </div>
          <div className="field">
            <label htmlFor="reg-email">{t("auth.email")}</label>
            <input id="reg-email" type="email" className="form-control" autoComplete="email" value={form.email} onChange={set("email")} />
          </div>
          <div className="field">
            <label htmlFor="reg-password">{t("auth.password")}</label>
            <PasswordInput
              id="reg-password"
              autoComplete="new-password"
              required
              minLength={8}
              value={form.password}
              onChange={set("password")}
            />
            <div className="field-help">{t("auth.password.help")}</div>
          </div>
          <div className="field">
            <label htmlFor="reg-confirm">{t("auth.confirm")}</label>
            <PasswordInput
              id="reg-confirm"
              autoComplete="new-password"
              required
              minLength={8}
              value={form.confirm}
              onChange={set("confirm")}
            />
          </div>
          <button type="submit" className="btn-ss btn-ss-primary w-100" disabled={busy}>{t("auth.register.btn")}</button>
        </form>
        <p className="switch">{t("auth.hasAccount")} <Link to="/login">{t("nav.login")}</Link></p>
      </div>
    </div>
  );
}
