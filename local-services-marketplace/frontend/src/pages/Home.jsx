import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, formatRupees } from "../api.js";
import { catName, useLang } from "../context.jsx";

const SERVICE_ICONS = {
  plumber: "bi-wrench-adjustable",
  electrician: "bi-plug-fill",
  painter: "bi-brush-fill",
  carpenter: "bi-hammer",
  mechanic: "bi-car-front-fill",
  "labour-helper": "bi-person-gear",
  "cleaning-services": "bi-bucket-fill",
  "home-services": "bi-house-gear-fill",
  "ac-appliance-repair": "bi-fan",
  welding: "bi-fire",
  "construction-worker": "bi-bricks",
};

export default function Home() {
  const { t, lang } = useLang();
  const navigate = useNavigate();
  const [services, setServices] = useState([]);
  const [error, setError] = useState("");
  const [fee, setFee] = useState(null);
  const [slug, setSlug] = useState("");
  const [q, setQ] = useState("");

  useEffect(() => {
    api("/api/services", { auth: false }).then(setServices).catch((e) => setError(e.message));
    api("/api/payments/pricing", { auth: false }).then(setFee).catch(() => {});
  }, []);

  const submit = (e) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (slug) params.set("cat", slug);
    if (q.trim()) params.set("q", q.trim());
    navigate(`/services?${params.toString()}`);
  };

  return (
    <>
      <section className="hero" style={{ paddingBottom: 12 }}>
        <div className="container-wide">
          <p className="hero-prompt">{t("hero.prompt")}</p>
          <h1 style={{ fontSize: "clamp(1.6rem,3.2vw,2.4rem)" }}>{t("hero.title")}</h1>
          <form className="search-bar" role="search" onSubmit={submit}>
            <select value={slug} onChange={(e) => setSlug(e.target.value)} aria-label={t("hero.search.service")}>
              <option value="">{t("hero.search.service")}</option>
              {services.map((s) => <option key={s.slug} value={s.slug}>{catName(s, lang)}</option>)}
            </select>
            <input type="search" value={q} onChange={(e) => setQ(e.target.value)}
              placeholder={t("hero.search.placeholder")} aria-label={t("hero.search.placeholder")} />
            <button type="submit">{t("hero.search.button")}</button>
          </form>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 16 }}>
        <div className="container-wide">
          {error && <div className="alert-ss error">{error}</div>}
          <div className="cat-panel">
            {services.map((s) => (
              <Link key={s.slug} className="cat-tile" to={`/services?cat=${encodeURIComponent(s.slug)}`}>
                <span className="cat-icon" aria-hidden="true"><i className={`bi ${SERVICE_ICONS[s.slug] || s.icon}`} /></span>
                <span>
                  <span className="cat-en d-block">{s.name_en}</span>
                  <span className="cat-hi d-block">{s.name_hi}</span>
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 8 }}>
        <div className="container-wide">
          <div className="section-head"><h2>{t("spot.title")}</h2></div>
          <div className="spot-row">
            <article className="spot marigold">
              <div>
                <div className="tag">{t("spot.1.tag")}</div>
                <h3>{t("spot.1.title")}</h3>
                <p>{t("spot.1.body")}</p>
              </div>
              <Link className="btn-ss btn-ss-primary btn-ss-sm align-self-start" to="/services?cat=plumber">{t("spot.1.cta")}</Link>
            </article>
            <article className="spot dark">
              <div>
                <div className="tag">{t("spot.2.tag")}</div>
                <h3>{t("spot.2.title")}</h3>
                <p>{t("spot.2.body")}</p>
              </div>
              <Link className="btn-ss btn-ss-light btn-ss-sm align-self-start" to="/services?cat=electrician">{t("spot.2.cta")}</Link>
            </article>
            <article className="spot">
              <div>
                <div className="tag">{t("spot.3.tag")}</div>
                <h3>{t("spot.3.title")}</h3>
                <p>{t("spot.3.body")}</p>
              </div>
              <Link className="btn-ss btn-ss-ghost btn-ss-sm align-self-start" to="/services?cat=ac-appliance-repair">{t("spot.3.cta")}</Link>
            </article>
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 8 }}>
        <div className="container-wide">
          <div className="section-head"><h2>{t("how.title")}</h2></div>
          <div className="steps">
            {[1, 2, 3].map((n) => (
              <div className="step" key={n}>
                <span className="step-no">{n}</span>
                <h3>{t(`how.${n}.title`)}</h3>
                <p>{t(`how.${n}.body`)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="vendor-band">
        <div className="container-wide row-flex">
          <div>
            <h2>{t("vendorBand.title")}</h2>
            <p>{t("vendorBand.body")}</p>
            <span className="price-chip">{fee ? formatRupees(fee.vendor_registration_fee_paise) : "₹100"}</span>
          </div>
          <Link className="btn-ss btn-ss-light" to="/register?role=vendor">{t("vendorBand.cta")}</Link>
        </div>
      </section>
    </>
  );
}
