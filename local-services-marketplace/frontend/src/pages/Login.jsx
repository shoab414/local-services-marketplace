import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth, useLang } from "../context.jsx";
import PasswordInput from "../components/PasswordInput.jsx";

export default function Login() {
  const { t } = useLang();
  const { loginWith } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await api("/api/auth/login", { body: { phone: phone.trim(), password }, auth: false });
      loginWith(data);
      setOk(t("auth.loginOk"));
      const next = params.get("next");
      navigate(next && next.startsWith("/") ? next : "/dashboard", { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1 className="auth-page-title">{t("auth.login.title")}</h1>
        <p className="auth-page-sub">{t("auth.login.sub")}</p>
        {error && <div className="alert-ss error">{error}</div>}
        {ok && <div className="alert-ss ok">{ok}</div>}
        <form className="form-ss" onSubmit={submit}>
          <div className="field">
            <label htmlFor="login-phone">{t("auth.phone")}</label>
            <input id="login-phone" className="form-control" inputMode="tel" autoComplete="tel" required maxLength={20}
              value={phone} onChange={(e) => setPhone(e.target.value)} />
            <div className="field-help">{t("auth.phone.help")}</div>
          </div>
          <div className="field">
            <label htmlFor="login-password">{t("auth.password")}</label>
            <PasswordInput
              id="login-password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" className="btn-ss btn-ss-primary w-100" disabled={busy}>{t("auth.login.btn")}</button>
        </form>
        <p className="switch">{t("auth.noAccount")} <Link to="/register">{t("nav.register")}</Link></p>
      </div>
    </div>
  );
}
