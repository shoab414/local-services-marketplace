import { useEffect, useState, useCallback } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, formatRupees } from "../api.js";
import { catName, useAuth, useLang, useLoc } from "../context.jsx";
import CheckoutModal from "../components/CheckoutModal.jsx";
import { useNavigate } from "react-router-dom";

export default function VendorDetail() {
  const { t, lang } = useLang();
  const { user } = useAuth();
  const loc = useLoc();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const id = params.get("id");
  const [vendor, setVendor] = useState(null);
  const [unlocked, setUnlocked] = useState(false);
  const [contact, setContact] = useState(null);
  const [pricing, setPricing] = useState(null);
  const [checkout, setCheckout] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const v = await api(`/api/vendors/${encodeURIComponent(id)}`, { auth: false });
      setVendor(v);
      if (user && user.role === "customer") {
        const list = await api("/api/customers/me/unlocked");
        setUnlocked(list.some((x) => x.id === v.id));
      }
    } catch (e) {
      setError(e.message);
    }
  }, [id, user]);

  useEffect(() => {
    if (!id) { setError(t("vendor.notFound")); return; }
    load();
    api("/api/payments/pricing", { auth: false }).then(setPricing).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const showContact = async () => {
    try { setContact(await api(`/api/vendors/${id}/contact`)); } catch (e) { setError(e.message); }
  };

  const startUnlock = () => {
    if (!user) return navigate(`/login?next=${encodeURIComponent(`/vendor?id=${id}`)}`);
    setCheckout(true);
  };

  if (error && !vendor) {
    return (
      <div className="container-wide" style={{ paddingTop: 28 }}>
        <div className="empty-state"><h3>{t("vendor.notFound")}</h3><p>{error}</p>
          <Link className="btn-ss btn-ss-primary" to="/services">{t("vendor.back")}</Link></div>
      </div>
    );
  }
  if (!vendor) return <div className="container-wide" style={{ paddingTop: 28 }}><p className="muted">{t("common.loading")}</p></div>;

  const primaryService = vendor.services[0];
  const primaryArea = vendor.areas[0];

  return (
    <div className="container-wide" style={{ paddingTop: 28, paddingBottom: 40 }}>
      <Link className="muted" to="/services">← {t("vendor.back")}</Link>
      <div className="layout-2col mt-3">
        <div>
          <h1 style={{ fontSize: "2rem" }}>{vendor.business_name}</h1>
          <div className="mb-2">{vendor.services.map((s) => <span key={s.id} className="chip">{catName(s, lang)}</span>)}</div>
          {vendor.experience_years != null && <p><i className="bi bi-award" /> {t("vendor.exp", { n: vendor.experience_years })}</p>}
          {vendor.description && <p className="mt-2" style={{ fontSize: "1.05rem" }}>{vendor.description}</p>}
          <h3 className="mt-4">{t("vendor.areas")}</h3>
          <div>{vendor.areas.map((a) => <span key={a.area} className="chip good">{a.area}, {a.city}</span>)}</div>
        </div>
        <aside className="panel">
          <h3>{t("vendor.contactTitle")}</h3>
          {unlocked ? (
            <>
              <span className="chip good"><i className="bi bi-unlock" /> {t("vendor.unlocked")}</span>
              {!contact ? (
                <div className="mt-3"><button className="btn-ss btn-ss-primary w-100" onClick={showContact}>{t("vendor.showContact")}</button></div>
              ) : (
                <div className="contact-box"><a href={`tel:${contact.contact_phone}`}><i className="bi bi-telephone" /> {contact.contact_phone}</a></div>
              )}
            </>
          ) : (
            <>
              <p className="locked-note">{t("vendor.locked")}</p>
              {pricing && primaryService && (
                <button className="btn-ss btn-ss-accent w-100" onClick={startUnlock}>{t("detail.unlock")}</button>
              )}
            </>
          )}
          {error && <div className="alert-ss error mt-2 mb-0">{error}</div>}
        </aside>
      </div>

      {checkout && pricing && primaryService && (
        <CheckoutModal
          pricing={pricing}
          scope={{
            service_id: primaryService.id,
            service_name: catName(primaryService, lang),
            city: loc.city || (primaryArea ? primaryArea.city : ""),
            area: loc.area || (primaryArea ? primaryArea.area : null),
          }}
          onClose={() => setCheckout(false)}
          onDone={() => { setUnlocked(true); load(); }}
        />
      )}
    </div>
  );
}
