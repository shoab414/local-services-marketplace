import { useEffect, useState } from "react";
import { api, formatRupees } from "../api.js";
import { catName, useLang, useLoc, useAuth } from "../context.jsx";
import RequireAuth from "../components/RequireAuth.jsx";

function Form() {
  const { t, lang } = useLang();
  const loc = useLoc();
  const [services, setServices] = useState([]);
  const [profile, setProfile] = useState(null);
  const [pricing, setPricing] = useState(null);
  const [form, setForm] = useState({
    business_name: "", description: "", experience_years: "", service_ids: [], areas: [], serviceCity: "",
    locationArea: "", latitude: "", longitude: "", landmark: "",
  });
  const [alert, setAlert] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/api/services", { auth: false }).then(setServices);
    api("/api/payments/pricing", { auth: false }).then(setPricing).catch(() => {});
    api("/api/vendors/me").then((p) => {
      setProfile(p);
      setForm({
        business_name: p.business_name,
        description: p.description || "",
        experience_years: p.experience_years ?? "",
        service_ids: p.services.map((s) => s.id),
        areas: p.areas.map((a) => a.area),
        serviceCity: p.areas[0]?.city || loc.city,
        locationArea: p.location?.area || "",
        latitude: p.location ? String(p.location.latitude) : "",
        longitude: p.location ? String(p.location.longitude) : "",
        landmark: p.location?.landmark || "",
      });
    }).catch(() => {});
  }, []);

  const toggle = (key, value, max) => {
    setForm((f) => {
      const has = f[key].includes(value);
      if (has) return { ...f, [key]: f[key].filter((v) => v !== value) };
      if (f[key].length >= max) return f;
      return { ...f, [key]: [...f[key], value] };
    });
  };

  const captureLocation = () => {
    const gps = loc.gps
      ? Promise.resolve(loc.gps)
      : loc.useCurrentLocation();
    gps.then(
      (coords) => {
        setForm((f) => ({
          ...f,
          latitude: String(coords.latitude),
          longitude: String(coords.longitude),
        }));
        setAlert(null);
      },
      (error) => setAlert({
        kind: "error",
        msg: t(error.name === "GeolocationUnavailable" ? "vr.locationUnavailable" : "vr.locationFailed"),
      }),
    );
  };

  const save = async (e) => {
    e.preventDefault();
    if (form.service_ids.length === 0 || form.areas.length === 0) return setAlert({ kind: "error", msg: t("err.required") });
    const hasLocation = form.latitude !== "" || form.longitude !== "" || form.landmark.trim() !== "";
    if (hasLocation && (!form.latitude || !form.longitude || !form.landmark.trim() || !form.areas.includes(form.locationArea))) {
      return setAlert({ kind: "error", msg: t("vr.locationRequired") });
    }
    setBusy(true);
    const body = {
      business_name: form.business_name.trim(),
      description: form.description.trim() || null,
      experience_years: form.experience_years === "" ? null : Number(form.experience_years),
      service_ids: form.service_ids,
      areas: form.areas.map((area) => ({ city: profile ? form.serviceCity : loc.city, area })),
      location: hasLocation ? {
        city: profile ? form.serviceCity : loc.city,
        area: form.locationArea,
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        landmark: form.landmark.trim(),
      } : null,
    };
    try {
      const saved = profile
        ? await api("/api/vendors/me", { method: "PATCH", body })
        : await api("/api/vendors/register", { body });
      setProfile(saved);
      setAlert({ kind: "ok", msg: t("vr.saved") });
    } catch (err) {
      setAlert({ kind: "error", msg: err.message });
    } finally {
      setBusy(false);
    }
  };

  const payFee = async () => {
    setBusy(true);
    try {
      const order = await api("/api/payments/test-order", { body: { purpose: "vendor_registration" } });
      await api("/api/payments/test-confirm", { body: { payment_id: order.id } });
      setProfile(await api("/api/vendors/me"));
    } catch (err) {
      setAlert({ kind: "error", msg: err.message });
    } finally {
      setBusy(false);
    }
  };

  const paid = profile?.registration_status === "paid";
  const approved = profile?.approval_status === "approved";
  const fee = pricing ? formatRupees(pricing.vendor_registration_fee_paise) : "";
  const serviceCity = profile ? form.serviceCity : loc.city;
  const availableAreas = loc.cities.find((city) => city.name === serviceCity)?.areas || [];

  return (
    <div className="container-wide" style={{ maxWidth: 820, paddingTop: 28, paddingBottom: 40 }}>
      <h1 style={{ fontSize: "2rem" }}>{t("vr.title")}</h1>
      <p className="muted">{t("vr.sub")}</p>
      {alert && <div className={`alert-ss ${alert.kind}`}>{alert.msg}</div>}

      {profile && (
        <div className="panel mb-3">
          <h3>{profile.business_name}</h3>
          <span className={`chip ${paid ? "good" : "warn"}`}>{paid ? t("vr.paid") : `${t("vr.fee")}: ${fee}`}</span>
          <span className="chip">{approved ? t("vr.approved") : t("vr.pending")}</span>
          {!paid && (
            <div className="mt-3">
              <button className="btn-ss btn-ss-accent" onClick={payFee} disabled={busy}>{t("vr.payNow")} ({fee})</button>
            </div>
          )}
        </div>
      )}

      <form className="panel form-ss" onSubmit={save}>
        <div className="field">
          <label htmlFor="vr-business">{t("vr.business")}</label>
          <input id="vr-business" className="form-control" required minLength={2} maxLength={160} value={form.business_name}
            onChange={(e) => setForm({ ...form, business_name: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="vr-desc">{t("vr.desc")}</label>
          <textarea id="vr-desc" className="form-control" rows={3} maxLength={1000} value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="vr-exp">{t("vr.exp")}</label>
          <input id="vr-exp" type="number" min={0} max={60} className="form-control" style={{ maxWidth: 160 }} value={form.experience_years}
            onChange={(e) => setForm({ ...form, experience_years: e.target.value })} />
        </div>
        <div className="field">
          <span className="d-block fw-semibold mb-2">{t("vr.services")}</span>
          <div className="checkbox-grid">
            {services.map((s) => (
              <label key={s.id}>
                <input type="checkbox" checked={form.service_ids.includes(s.id)}
                  disabled={!form.service_ids.includes(s.id) && form.service_ids.length >= 5}
                  onChange={() => toggle("service_ids", s.id, 5)} /> {catName(s, lang)}
              </label>
            ))}
          </div>
        </div>
        <div className="field">
          <span className="d-block fw-semibold mb-2">{t("vr.areas")}</span>
          {!serviceCity && <p className="muted">{t("vr.chooseLocation")}</p>}
          <div className="checkbox-grid">
            {availableAreas.map((a) => (
              <label key={a}>
                <input type="checkbox" checked={form.areas.includes(a)}
                  disabled={!form.areas.includes(a) && form.areas.length >= 5}
                  onChange={() => toggle("areas", a, 5)} /> {a}
              </label>
            ))}
          </div>
        </div>
        <div className="field">
          <span className="d-block fw-semibold mb-2">{t("vr.location")}</span>
          <p className="muted">{t("vr.locationPrivacy")}</p>
          <button type="button" className="btn-ss btn-ss-ghost btn-ss-sm" onClick={captureLocation}>
            <i className="bi bi-crosshair me-1" aria-hidden="true" />{t("vr.useMyLocation")}
          </button>
          {form.latitude !== "" && form.longitude !== "" && (
            <span className="chip good ms-2">{t("vr.locationCaptured")}</span>
          )}
          <div className="field mt-3">
            <label htmlFor="vr-location-area">{t("vr.locationArea")}</label>
            <select id="vr-location-area" className="form-select" value={form.locationArea}
              onChange={(e) => setForm({ ...form, locationArea: e.target.value })}>
              <option value="">{t("vr.chooseArea")}</option>
              {form.areas.map((area) => <option key={area} value={area}>{area}</option>)}
            </select>
          </div>
          <div className="field">
            <label htmlFor="vr-landmark">{t("vr.landmark")}</label>
            <input id="vr-landmark" className="form-control" maxLength={160} value={form.landmark}
              onChange={(e) => setForm({ ...form, landmark: e.target.value })} />
          </div>
          {form.latitude !== "" && form.longitude !== "" && (
            <button type="button" className="btn-ss btn-ss-ghost btn-ss-sm"
              onClick={() => setForm({ ...form, latitude: "", longitude: "", landmark: "" })}>
              {t("vr.clearLocation")}
            </button>
          )}
        </div>
        <button type="submit" className="btn-ss btn-ss-primary" disabled={busy}>{t("vr.submit")}</button>
      </form>
    </div>
  );
}

export default function VendorRegister() {
  return <RequireAuth role="vendor"><Form /></RequireAuth>;
}
