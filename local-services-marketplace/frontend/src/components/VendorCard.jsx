import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { catName, useLang } from "../context.jsx";

export default function VendorCard({ vendor, unlocked }) {
  const { t, lang } = useLang();
  const [contact, setContact] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const showContact = async () => {
    setBusy(true);
    try {
      setContact(await api(`/api/vendors/${vendor.id}/contact`));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <article className="vendor-card">
      <div>
        <h3>{vendor.business_name}</h3>
        {vendor.experience_years != null && (
          <div className="meta"><span><i className="bi bi-award" /> {t("vendor.exp", { n: vendor.experience_years })}</span></div>
        )}
        <div>{vendor.services.map((s) => <span key={s.id} className="chip">{catName(s, lang)}</span>)}</div>
        <div style={{ marginTop: 4 }}>{vendor.areas.map((a) => <span key={a.area} className="chip good">{a.area}</span>)}</div>
        {vendor.distance_km != null && (
          <div className="meta mt-2">
            <span><i className="bi bi-geo-alt" /> {t("vendor.distance", { distance: vendor.distance_km })}</span>
            {vendor.nearby_landmark && <span>{t("vendor.nearLandmark", { landmark: vendor.nearby_landmark })}</span>}
          </div>
        )}
        {vendor.description && <p className="muted mt-2 mb-0" style={{ fontSize: ".97rem" }}>{vendor.description}</p>}
        {!unlocked && <p className="locked-note mt-2 mb-0"><i className="bi bi-lock" /> {t("vendor.locked")}</p>}
        {error && <div className="alert-ss error mt-2 mb-0">{error}</div>}
        {contact && (
          <div className="contact-box">
            <strong>{t("vendor.contactTitle")}</strong><br />
            {contact.business_name}<br />
            <a href={`tel:${contact.contact_phone}`}><i className="bi bi-telephone" /> {contact.contact_phone}</a>
          </div>
        )}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 8, alignItems: "flex-end" }}>
        {unlocked ? (
          <>
            {!contact && (
              <button type="button" className="btn-ss btn-ss-primary btn-ss-sm" onClick={showContact} disabled={busy}>
                {t("vendor.showContact")}
              </button>
            )}
            <span className="chip good"><i className="bi bi-unlock" /> {t("vendor.unlocked")}</span>
          </>
        ) : (
          <Link className="btn-ss btn-ss-ghost btn-ss-sm" to={`/vendor?id=${vendor.id}`}>{t("vendor.viewProfile")}</Link>
        )}
      </div>
    </article>
  );
}
