import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, formatRupees } from "../api.js";
import { catName, useAuth, useLang } from "../context.jsx";
import RequireAuth from "../components/RequireAuth.jsx";

function CustomerView() {
  const { t, lang } = useLang();
  const [unlocked, setUnlocked] = useState(null);
  const [payments, setPayments] = useState([]);
  const [contacts, setContacts] = useState({});
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/customers/me/unlocked").then(setUnlocked).catch((e) => setError(e.message));
    api("/api/payments/me").then(setPayments).catch(() => {});
  }, []);

  const reveal = async (id) => {
    try {
      const c = await api(`/api/vendors/${id}/contact`);
      setContacts((prev) => ({ ...prev, [id]: c.contact_phone }));
    } catch (e) { setError(e.message); }
  };

  return (
    <>
      <section id="unlocked" className="mt-4">
        <h2>{t("dash.unlocked")}</h2>
        <p className="muted">{t("dash.unlockedSub")}</p>
        {error && <div className="alert-ss error">{error}</div>}
        {unlocked && unlocked.length === 0 && (
          <div className="empty-state"><h3>{t("dash.noUnlocks")}</h3><Link className="btn-ss btn-ss-primary" to="/services">{t("dash.browse")}</Link></div>
        )}
        {unlocked && unlocked.map((v) => (
          <article className="vendor-card" key={v.id}>
            <div>
              <h3>{v.business_name}</h3>
              <div>{v.services.map((s) => <span key={s.id} className="chip">{catName(s, lang)}</span>)}</div>
              <div className="mt-1">{v.areas.map((a) => <span key={a.area} className="chip good">{a.area}</span>)}</div>
              {contacts[v.id] && <div className="contact-box"><a href={`tel:${contacts[v.id]}`}><i className="bi bi-telephone" /> {contacts[v.id]}</a></div>}
            </div>
            {!contacts[v.id] && <button className="btn-ss btn-ss-primary btn-ss-sm" onClick={() => reveal(v.id)}>{t("vendor.showContact")}</button>}
          </article>
        ))}
      </section>
      <section className="mt-5">
        <h2>{t("dash.payments")}</h2>
        {payments.length === 0 ? <p className="muted">{t("dash.paymentsEmpty")}</p> : (
          <div className="table-wrap">
            <table className="table-ss">
              <thead><tr><th>#</th><th>Purpose</th><th>Amount</th><th>Status</th><th>Provider</th></tr></thead>
              <tbody>
                {payments.map((p) => (
                  <tr key={p.id}><td>{p.id}</td><td>{p.purpose}</td><td>{formatRupees(p.amount_paise)}</td><td>{p.status}</td><td>{p.provider}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}

function VendorView() {
  const { t } = useLang();
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api("/api/vendors/me").then(setProfile).catch((e) => setError(e.message));
  }, []);
  if (error) return <div className="alert-ss info">{t("vr.sub")} <Link to="/vendor-register">{t("vr.submit")}</Link></div>;
  if (!profile) return <p className="muted">{t("common.loading")}</p>;
  const paid = profile.registration_status === "paid";
  const approved = profile.approval_status === "approved";
  return (
    <section className="mt-4">
      <h2>{t("dash.vendorProfile")}</h2>
      <div className="stat-row">
        <div className="stat"><div className="num">{paid ? "✓" : "–"}</div><div className="lbl">{t("vr.fee")}</div></div>
        <div className="stat"><div className="num">{approved ? "✓" : "…"}</div><div className="lbl">{approved ? t("vr.approved") : t("vr.pending")}</div></div>
        <div className="stat"><div className="num">{profile.services.length}</div><div className="lbl">{t("vendor.services")}</div></div>
      </div>
      <div className="panel">
        <h3>{profile.business_name}</h3>
        <p className="muted mb-2">{profile.description}</p>
        <Link className="btn-ss btn-ss-ghost btn-ss-sm" to="/vendor-register">{t("vr.title")}</Link>
      </div>
    </section>
  );
}

function DashboardInner() {
  const { t } = useLang();
  const { user } = useAuth();
  const navigate = useNavigate();
  const here = useLocation();
  useEffect(() => {
    if (user.role === "admin") navigate("/admin", { replace: true });
    if (here.hash === "#unlocked") document.getElementById("unlocked")?.scrollIntoView();
  }, [user, navigate, here.hash]);
  return (
    <div className="container-wide" style={{ paddingTop: 28, paddingBottom: 40 }}>
      <h1 style={{ fontSize: "2rem" }}>{t("dash.title")}</h1>
      <p className="muted">{t("dash.signedIn")} <strong>{user.full_name}</strong> · {t("dash.role")}: {user.role}</p>
      {user.role === "vendor" ? <VendorView /> : user.role === "customer" ? <CustomerView /> : null}
    </div>
  );
}

export default function Dashboard() {
  return <RequireAuth><DashboardInner /></RequireAuth>;
}
