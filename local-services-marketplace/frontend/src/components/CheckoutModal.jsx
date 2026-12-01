import { useState } from "react";
import { api, formatRupees } from "../api.js";
import { useLang } from "../context.jsx";
import { Link } from "react-router-dom";

/* Shared unlock checkout. Order -> confirm (test mode) -> unlock. The backend applies every rule. */
export default function CheckoutModal({ scope, pricing, onClose, onDone }) {
  const { t } = useLang();
  const [phase, setPhase] = useState("summary"); // summary | busy | done | error
  const [message, setMessage] = useState("");
  const [unlocked, setUnlocked] = useState([]);
  const price = formatRupees(pricing.contact_unlock_package_paise);
  const n = pricing.contact_unlock_package_profiles;
  const areaText = scope.area || scope.city;

  const pay = async () => {
    setPhase("busy");
    try {
      setMessage(t("checkout.processing"));
      const order = await api("/api/payments/test-order", {
        body: { purpose: "contact_unlock", service_id: scope.service_id, city: scope.city, area: scope.area || null },
      });
      const paid = await api("/api/payments/test-confirm", { body: { payment_id: order.id } });
      setMessage(t("checkout.unlocking"));
      const result = await api("/api/unlocks", { body: { payment_id: paid.id } });
      setUnlocked(result.unlocked_vendors);
      setMessage(result.message);
      setPhase("done");
      onDone && onDone(result);
    } catch (err) {
      setMessage(err.message);
      setPhase("error");
    }
  };

  return (
    <div className="modal-backdrop-ss" role="dialog" aria-modal="true" aria-labelledby="checkout-title">
      <div className="modal-card-ss">
        <div className="modal-head-ss">
          <h3 id="checkout-title">{phase === "done" ? t("checkout.done") : t("checkout.title")}</h3>
          <button type="button" className="btn-close" aria-label={t("common.close")} onClick={onClose} />
        </div>
        <div className="modal-body-ss">
          {phase === "summary" && (
            <>
              <p className="notice-sim mb-3">{t("checkout.simNotice")}</p>
              <p>{t("checkout.summary", { n, area: areaText, city: scope.city, price })}</p>
              <p className="muted" style={{ fontSize: ".92rem" }}>{scope.service_name}</p>
            </>
          )}
          {phase === "busy" && <div className="alert-ss info">{message}</div>}
          {phase === "error" && <div className="alert-ss error">{message}</div>}
          {phase === "done" && (
            <>
              <p>{message}</p>
              <ul className="list-unstyled mb-0">
                {unlocked.map((v) => <li key={v.id} className="mb-1">✓ {v.business_name}</li>)}
              </ul>
            </>
          )}
        </div>
        <div className="modal-foot-ss">
          {phase === "summary" && (
            <>
              <button type="button" className="btn-ss btn-ss-ghost" onClick={onClose}>{t("checkout.cancel")}</button>
              <button type="button" className="btn-ss btn-ss-accent" onClick={pay}>{t("checkout.confirm", { price })}</button>
            </>
          )}
          {phase === "error" && (
            <>
              <button type="button" className="btn-ss btn-ss-ghost" onClick={onClose}>{t("common.close")}</button>
              <button type="button" className="btn-ss btn-ss-accent" onClick={() => setPhase("summary")}>{t("common.back")}</button>
            </>
          )}
          {phase === "done" && (
            <>
              <Link className="btn-ss btn-ss-primary" to="/dashboard#unlocked">{t("checkout.goUnlocked")}</Link>
              <button type="button" className="btn-ss btn-ss-ghost" onClick={onClose}>{t("common.close")}</button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
