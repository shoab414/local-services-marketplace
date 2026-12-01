import { useEffect, useState, useCallback } from "react";
import { api, formatRupees } from "../api.js";
import { useLang } from "../context.jsx";
import RequireAuth from "../components/RequireAuth.jsx";

function useFlash() {
  const [flash, setFlash] = useState(null);
  const show = (kind, msg) => {
    setFlash({ kind, msg });
    setTimeout(() => setFlash(null), 3500);
  };
  return [flash, show];
}

function Vendors({ show }) {
  const { t } = useLang();
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api("/api/admin/vendors").then(setRows).catch((e) => show("error", e.message)), [show]);
  useEffect(() => { load(); }, [load]);

  const act = async (id, status) => {
    try {
      await api(`/api/admin/vendors/${id}/status`, { method: "PATCH", body: { approval_status: status } });
      show("ok", t("admin.saved"));
      load();
    } catch (e) { show("error", e.message); }
  };

  if (!rows) return <p className="muted">{t("common.loading")}</p>;
  if (rows.length === 0) return <p className="muted">{t("admin.none")}</p>;
  return (
    <div className="table-wrap">
      <table className="table-ss">
        <thead><tr><th>Provider</th><th>Services</th><th>Areas</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          {rows.map((v) => (
            <tr key={v.id}>
              <td><strong>{v.business_name}</strong><div className="muted" style={{ fontSize: ".85rem" }}>{v.phone}{v.email ? ` · ${v.email}` : ""}</div></td>
              <td>{v.services.map((s) => s.name_en).join(", ")}</td>
              <td>{v.areas.map((a) => a.area).join(", ")}</td>
              <td>
                <span className={`chip ${v.registration_status === "paid" ? "good" : "warn"}`}>{v.registration_status}</span>
                <br /><span className="chip">{v.approval_status}</span>
              </td>
              <td style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {v.approval_status !== "approved" && <button className="btn-ss btn-ss-primary btn-ss-sm" onClick={() => act(v.id, "approved")}>{t("admin.approve")}</button>}
                {v.approval_status !== "rejected" && <button className="btn-ss btn-ss-ghost btn-ss-sm" onClick={() => act(v.id, "rejected")}>{t("admin.reject")}</button>}
                {v.approval_status === "approved" && <button className="btn-ss btn-ss-ghost btn-ss-sm" onClick={() => act(v.id, "suspended")}>{t("admin.suspend")}</button>}
                {v.approval_status === "suspended" && <button className="btn-ss btn-ss-primary btn-ss-sm" onClick={() => act(v.id, "approved")}>{t("admin.restore")}</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Categories({ show }) {
  const { t } = useLang();
  const [rows, setRows] = useState(null);
  const [draft, setDraft] = useState({ name_en: "", name_hi: "", icon: "bi-tools" });
  const load = useCallback(() => api("/api/admin/services").then(setRows).catch((e) => show("error", e.message)), [show]);
  useEffect(() => { load(); }, [load]);

  const save = async (s) => {
    try {
      await api(`/api/admin/services/${s.id}`, { method: "PATCH", body: { name_en: s.name_en, name_hi: s.name_hi, is_active: s.is_active } });
      show("ok", t("admin.saved"));
    } catch (e) { show("error", e.message); }
  };
  const update = (id, key, value) => setRows(rows.map((r) => (r.id === id ? { ...r, [key]: value } : r)));
  const add = async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/services", { body: draft });
      setDraft({ name_en: "", name_hi: "", icon: "bi-tools" });
      show("ok", t("admin.saved"));
      load();
    } catch (err) { show("error", err.message); }
  };

  if (!rows) return <p className="muted">{t("common.loading")}</p>;
  return (
    <>
      <div className="table-wrap">
        <table className="table-ss">
          <thead><tr><th>English</th><th>हिन्दी</th><th>Icon</th><th>Active</th><th /></tr></thead>
          <tbody>
            {rows.map((s) => (
              <tr key={s.id}>
                <td><input className="form-control form-control-sm" value={s.name_en} onChange={(e) => update(s.id, "name_en", e.target.value)} /></td>
                <td><input className="form-control form-control-sm" value={s.name_hi} onChange={(e) => update(s.id, "name_hi", e.target.value)} /></td>
                <td><code>{s.icon}</code></td>
                <td><input type="checkbox" checked={s.is_active} onChange={(e) => update(s.id, "is_active", e.target.checked)} /></td>
                <td><button className="btn-ss btn-ss-primary btn-ss-sm" onClick={() => save(s)}>{t("common.save")}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <form className="panel form-ss mt-4" style={{ maxWidth: 640 }} onSubmit={add}>
        <h3>Add category</h3>
        <div className="row g-2">
          <div className="col-md-6"><input className="form-control" placeholder="English name" required minLength={2} value={draft.name_en} onChange={(e) => setDraft({ ...draft, name_en: e.target.value })} /></div>
          <div className="col-md-6"><input className="form-control" placeholder="हिन्दी नाम" required value={draft.name_hi} onChange={(e) => setDraft({ ...draft, name_hi: e.target.value })} /></div>
          <div className="col-md-8"><input className="form-control" placeholder="bi-tools" value={draft.icon} onChange={(e) => setDraft({ ...draft, icon: e.target.value })} /></div>
          <div className="col-md-4"><button className="btn-ss btn-ss-primary w-100" type="submit">{t("common.save")}</button></div>
        </div>
      </form>
    </>
  );
}

function Pricing({ show }) {
  const { t } = useLang();
  const [p, setP] = useState(null);
  useEffect(() => { api("/api/admin/pricing").then(setP).catch((e) => show("error", e.message)); }, [show]);
  if (!p) return <p className="muted">{t("common.loading")}</p>;
  const submit = async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/pricing", { method: "PATCH", body: {
        vendor_registration_fee_paise: Number(p.vendor_registration_fee_paise),
        contact_unlock_package_paise: Number(p.contact_unlock_package_paise),
        contact_unlock_package_profiles: Number(p.contact_unlock_package_profiles),
      } });
      show("ok", t("admin.saved"));
    } catch (err) { show("error", err.message); }
  };
  const field = (label, key, min, max) => (
    <div className="field">
      <label>{label}</label>
      <input type="number" min={min} max={max} className="form-control" value={p[key]} onChange={(e) => setP({ ...p, [key]: e.target.value })} />
    </div>
  );
  return (
    <form className="panel form-ss" style={{ maxWidth: 640 }} onSubmit={submit}>
      <p className="muted">Payment mode: <strong>{p.payment_mode}</strong>. Prices are stored in paise (100 paise = ₹1).</p>
      {field("Vendor registration fee (paise)", "vendor_registration_fee_paise", 0)}
      {field("Contact unlock package price (paise)", "contact_unlock_package_paise", 0)}
      {field("Providers included per package", "contact_unlock_package_profiles", 1, 20)}
      <button className="btn-ss btn-ss-primary" type="submit">{t("common.save")}</button>
    </form>
  );
}

function Payments() {
  const { t } = useLang();
  const [data, setData] = useState(null);
  useEffect(() => {
    Promise.all([api("/api/admin/payments"), api("/api/admin/unlocks")]).then(([payments, unlocks]) => setData({ payments, unlocks }));
  }, []);
  if (!data) return <p className="muted">{t("common.loading")}</p>;
  return (
    <>
      <h3>Payments ({data.payments.length})</h3>
      <div className="table-wrap mb-4">
        <table className="table-ss">
          <thead><tr><th>#</th><th>Purpose</th><th>Amount</th><th>Status</th><th>Scope</th><th>Unlock applied</th></tr></thead>
          <tbody>
            {data.payments.map((p) => (
              <tr key={p.id}><td>{p.id}</td><td>{p.purpose}</td><td>{formatRupees(p.amount_paise)}</td><td>{p.status}</td>
                <td>{[p.scope_city, p.scope_area].filter(Boolean).join(" · ") || "-"}</td><td>{p.unlock_applied_at ? "yes" : "no"}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3>Unlocks ({data.unlocks.length})</h3>
      <div className="table-wrap">
        <table className="table-ss">
          <thead><tr><th>#</th><th>Customer ID</th><th>Vendor ID</th><th>Payment ID</th></tr></thead>
          <tbody>
            {data.unlocks.map((u) => <tr key={u.id}><td>{u.id}</td><td>{u.customer_id}</td><td>{u.vendor_id}</td><td>{u.payment_id}</td></tr>)}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Reports({ show }) {
  const { t } = useLang();
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api("/api/admin/reports").then(setRows).catch((e) => show("error", e.message)), [show]);
  useEffect(() => { load(); }, [load]);
  if (!rows) return <p className="muted">{t("common.loading")}</p>;
  if (rows.length === 0) return <p className="muted">{t("admin.none")}</p>;
  const close = async (id) => {
    try { await api(`/api/admin/reports/${id}`, { method: "PATCH", body: { status: "closed" } }); load(); }
    catch (e) { show("error", e.message); }
  };
  return (
    <div className="table-wrap">
      <table className="table-ss">
        <thead><tr><th>#</th><th>Vendor ID</th><th>Reason</th><th>Status</th><th /></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}><td>{r.id}</td><td>{r.vendor_id}</td><td>{r.reason}</td><td>{r.status}</td>
              <td>{r.status !== "closed" && <button className="btn-ss btn-ss-ghost btn-ss-sm" onClick={() => close(r.id)}>Close</button>}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AdminInner() {
  const { t } = useLang();
  const [tab, setTab] = useState("vendors");
  const [flash, show] = useFlash();
  const tabs = [
    ["vendors", t("admin.vendors")],
    ["categories", t("admin.categories")],
    ["pricing", t("admin.pricing")],
    ["payments", t("admin.payments")],
    ["reports", t("admin.reports")],
  ];
  return (
    <div className="container-wide" style={{ paddingTop: 28, paddingBottom: 40 }}>
      <h1 style={{ fontSize: "2rem" }}>{t("admin.title")}</h1>
      {flash && <div className={`alert-ss ${flash.kind === "ok" ? "ok" : "error"}`}>{flash.msg}</div>}
      <div className="tabs-ss" role="tablist">
        {tabs.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}>{label}</button>
        ))}
      </div>
      {tab === "vendors" && <Vendors show={show} />}
      {tab === "categories" && <Categories show={show} />}
      {tab === "pricing" && <Pricing show={show} />}
      {tab === "payments" && <Payments />}
      {tab === "reports" && <Reports show={show} />}
    </div>
  );
}

export default function Admin() {
  return <RequireAuth role="admin"><AdminInner /></RequireAuth>;
}
