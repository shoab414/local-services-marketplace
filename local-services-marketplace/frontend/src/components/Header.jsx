import { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth, useLang, useLoc } from "../context.jsx";

export default function Header() {
  const { t, lang, setLang } = useLang();
  const { user, logout } = useAuth();
  const loc = useLoc();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const menuRef = useRef(null);

  useEffect(() => {
    const close = (e) => { if (menuRef.current && !menuRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("click", close);
    return () => document.removeEventListener("click", close);
  }, []);

  const pickCity = (city) => {
    loc.setCity(city);
    setOpen(false);
  };

  const useMyLocation = () => {
    loc.useCurrentLocation().then(
      () => {
        setOpen(false);
        navigate("/services");
      },
      () => {},
    );
  };

  const gpsLandmark = loc.osmLandmark
    ? t("loc.osmLandmark", { landmark: loc.osmLandmark })
    : loc.landmarkLoading
      ? t("loc.landmarkLoading")
      : loc.nearestLandmark
        ? t("loc.nearLandmark", { landmark: loc.nearestLandmark })
        : null;
  const gpsLocationName = loc.gps
    ? [
      loc.area && loc.city ? t("loc.gpsArea", { area: loc.area, city: loc.city }) : null,
      gpsLandmark,
    ].filter(Boolean).join(" · ") || t("loc.currentLocation")
    : null;
  const locationLabel = loc.gps
    ? gpsLocationName
    : (loc.area ? `${loc.city} · ${loc.area}` : loc.city || t("loc.chooseLocation"));

  return (
    <header className="site-header">
      <div className="bar">
        <div className="loc-picker" ref={menuRef}>
          <button className="loc-btn" type="button" aria-haspopup="true" aria-expanded={open}
            aria-label={t("loc.pick")} onClick={(e) => { e.stopPropagation(); setOpen(!open); }}>
            <span className="pin"><i className="bi bi-geo-alt-fill" /></span>
            <span>
              <span className="loc-label">{t("loc.label")}</span>
              <span className="loc-value">{locationLabel}</span>
            </span>
            <i className="bi bi-chevron-down" aria-hidden="true" style={{ fontSize: ".8rem" }} />
          </button>
          {open && (
            <div className="loc-menu open" role="menu">
              <p className="px-3 py-2 mb-0 small text-muted">{t("loc.osmPrivacy")}</p>
              <button type="button" role="menuitem" onClick={useMyLocation} disabled={loc.locating}>
                <i className="bi bi-crosshair me-2" aria-hidden="true" />
                {loc.locating ? t("loc.locating") : t("loc.useMyLocation")}
              </button>
              {loc.geoError && (
                <p className="px-3 py-2 mb-0 text-danger" role="alert">
                  {t(loc.geoError === "unavailable" ? "loc.geoUnavailable" : "loc.geoFailed")}
                </p>
              )}
              {loc.landmarkError && (
                <p className="px-3 py-2 mb-0 text-danger" role="alert">
                  {t(`loc.landmarkError.${loc.landmarkError}`)}
                </p>
              )}
              {loc.gps && (
                <div className="px-3 py-2">
                  <p className="mb-1">{gpsLocationName}</p>
                  {loc.osmLandmark && (
                    <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer" className="small">
                      © OpenStreetMap contributors
                    </a>
                  )}
                </div>
              )}
              {loc.cities.map((city) => (
                <div key={city.name}>
                  <button type="button" role="menuitem"
                    aria-current={!loc.gps && city.name === loc.city}
                    onClick={() => pickCity(city.name)}>{city.name}</button>
                </div>
              ))}
            </div>
          )}
        </div>

        <Link className="brand" to="/" aria-label="SewaSetu home">
          <span className="brand-mark" aria-hidden="true" />
          <span className="brand-name">SewaSetu</span>
        </Link>

        <form className="header-search" role="search"
          onSubmit={(e) => { e.preventDefault(); navigate(`/services?q=${encodeURIComponent(q.trim())}`); }}>
          <i className="bi bi-search" aria-hidden="true" />
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)}
            placeholder={t("search.header")} aria-label={t("search.header")} />
        </form>

        <div className="header-actions">
          <div className="lang-toggle" role="group" aria-label={t("footer.lang")}>
            <button type="button" aria-pressed={lang === "en"} onClick={() => setLang("en")}>EN</button>
            <button type="button" aria-pressed={lang === "hi"} onClick={() => setLang("hi")}>हिं</button>
          </div>
          {user ? (
            <>
              <Link className="btn-ss btn-ss-ghost btn-ss-sm btn-ss-desktop" to="/dashboard">{user.full_name.split(" ")[0]}</Link>
              <button className="btn-ss btn-ss-primary btn-ss-sm" type="button"
                onClick={() => { logout(); navigate("/"); }}>{t("nav.logout")}</button>
            </>
          ) : (
            <>
              <Link className="btn-ss btn-ss-ghost btn-ss-sm btn-ss-desktop" to="/login">{t("nav.login")}</Link>
              <Link className="btn-ss btn-ss-primary btn-ss-sm" to="/register">{t("nav.register")}</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
