import { useEffect, useState, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import { api, formatRupees } from "../api.js";
import { catName, useAuth, useLang, useLoc } from "../context.jsx";
import VendorCard from "../components/VendorCard.jsx";
import CheckoutModal from "../components/CheckoutModal.jsx";
import { useNavigate } from "react-router-dom";

const PAGE_SIZE = 9;

export default function Services() {
  const { t, lang } = useLang();
  const { user } = useAuth();
  const loc = useLoc();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [services, setServices] = useState([]);
  const [results, setResults] = useState({
    items: [], total: 0, page: 1, matched_city: null, matched_area: null, nearest_landmark: null, fallback: false,
  });
  const [unlockedIds, setUnlockedIds] = useState(new Set());
  const [pricing, setPricing] = useState(null);
  const [checkout, setCheckout] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const catSlug = params.get("cat") || "";
  const q = (params.get("q") || "").trim();
  const selected = services.find((s) => s.slug === catSlug) || null;
  const noMatch = q && !catSlug;

  useEffect(() => {
    if (loc.gps) {
      setResults({
        items: [], total: 0, page: 1, matched_city: null, matched_area: null, nearest_landmark: null, fallback: false,
      });
    }
  }, [loc.gps?.latitude, loc.gps?.longitude]);

  useEffect(() => {
    api("/api/services", { auth: false }).then((list) => {
      setServices(list);
      if (!params.get("cat") && q) {
        const needle = q.toLowerCase();
        const match = list.find((s) => s.name_en.toLowerCase().includes(needle) || s.name_hi.includes(q));
        if (match) setParams({ cat: match.slug }, { replace: true });
      }
    }).catch((e) => setError(e.message));
    api("/api/payments/pricing", { auth: false }).then(setPricing).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadUnlocked = useCallback(async () => {
    if (!user || user.role !== "customer") return new Set();
    try {
      const list = await api("/api/customers/me/unlocked");
      return new Set(list.map((v) => v.id));
    } catch {
      return new Set();
    }
  }, [user]);

  const load = useCallback(async (page = 1) => {
    if (!loc.gps && !loc.area) return;
    setLoading(true);
    setError("");
    try {
      const sp = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
      if (loc.gps) {
        sp.set("latitude", String(loc.gps.latitude));
        sp.set("longitude", String(loc.gps.longitude));
      } else {
        sp.set("city", loc.city);
        sp.set("area", loc.area);
      }
      if (selected) sp.set("service_id", String(selected.id));
      const [data, unlocked] = await Promise.all([api(`/api/vendors?${sp.toString()}`, { auth: false }), loadUnlocked()]);
      setUnlockedIds(unlocked);
      setResults((prev) => ({
        items: page === 1 ? data.items : [...prev.items, ...data.items],
        total: data.total,
        page: data.page,
        pageSize: data.page_size,
        matched_city: page === 1 ? data.matched_city : prev.matched_city,
        matched_area: page === 1 ? data.matched_area : prev.matched_area,
        nearest_landmark: page === 1 ? data.nearest_landmark : prev.nearest_landmark,
        fallback: page === 1 ? data.fallback : prev.fallback,
      }));
      if (page === 1 && loc.gps) {
        loc.setGpsResolvedLocation(data.matched_city, data.matched_area, data.nearest_landmark);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [loc.area, loc.city, loc.gps?.latitude, loc.gps?.longitude, loc.setGpsResolvedLocation, selected, loadUnlocked]);

  useEffect(() => { load(1); }, [load]);

  const startUnlock = () => {
    if (!user) {
      navigate(`/login?next=${encodeURIComponent(`/services?${params.toString()}`)}`);
      return;
    }
    if (user.role !== "customer") {
      setError(t("checkout.needLogin"));
      return;
    }
    setCheckout(true);
  };

  const onFilter = (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const area = f.get("area");
    if (area && (!loc.gps || area !== loc.area)) {
      loc.setArea(area);
    }
    const next = new URLSearchParams();
    if (f.get("cat")) next.set("cat", f.get("cat"));
    setParams(next);
  };

  const n = pricing ? pricing.contact_unlock_package_profiles : 3;
  const price = pricing ? formatRupees(pricing.contact_unlock_package_paise) : "";
  const hasMore = results.items.length < results.total;

  return (
    <div className="container-wide">
      <div className="page-title">
        <h1 style={{ fontSize: "2rem" }}>{t("services.title")}</h1>
        <p>{t("cats.sub")}</p>
      </div>
      {!loc.gps && !loc.area && (
        <div className="alert-ss info">{t("services.chooseLocation")}</div>
      )}
      {noMatch && <div className="alert-ss info">{`"${q}": ${t("search.noMatch")}`}</div>}
      {error && <div className="alert-ss error">{error}</div>}
      <div className="layout-2col">
        <aside className="panel" style={{ position: "sticky", top: 90 }}>
          <h3>{t("services.filters")}</h3>
          <form className="form-ss" onSubmit={onFilter} key={`${catSlug}-${loc.city}-${loc.area}-${lang}`}>
            <div className="field">
              <label htmlFor="filter-cat">{t("services.category")}</label>
              <select id="filter-cat" name="cat" className="form-select" defaultValue={catSlug}>
                <option value="">{t("cats.title")}</option>
                {services.map((s) => <option key={s.slug} value={s.slug}>{catName(s, lang)}</option>)}
              </select>
            </div>
            <div className="field">
              <label htmlFor="filter-area">{t("services.area")}</label>
              <select id="filter-area" name="area" className="form-select" defaultValue={loc.area || ""} disabled={!loc.city}>
                {!loc.area && <option value="" disabled>{t("services.chooseArea")}</option>}
                {(loc.cities.find((c) => c.name === loc.city)?.areas || []).map((a) => <option key={a} value={a}>{a}</option>)}
              </select>
              {loc.gps && (
                <p className="small text-muted mb-0" aria-live="polite">
                  {results.matched_area || loc.area
                    ? t("services.gpsArea", {
                      area: results.matched_area || loc.area,
                      city: results.matched_city || loc.city,
                    })
                    : loading || loc.locating
                      ? t("services.gpsAreaLoading")
                      : t("services.gpsAreaUnavailable")}
                </p>
              )}
            </div>
            <p className="small text-muted mb-2">{t("loc.osmPrivacy")}</p>
            <button type="button" className="btn-ss btn-ss-ghost w-100" disabled={loc.locating}
              onClick={() => loc.useCurrentLocation().catch(() => {})}>
              <i className="bi bi-crosshair me-1" aria-hidden="true" />
              {loc.locating ? t("loc.locating") : t("loc.useMyLocation")}
            </button>
            {loc.landmarkError && (
              <p className="small text-danger mb-0" role="alert">
                {t(`loc.landmarkError.${loc.landmarkError}`)}
              </p>
            )}
            {loc.osmLandmark && (
              <p className="small mb-0">
                <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
                  © OpenStreetMap contributors
                </a>
              </p>
            )}
            {loc.geoError && (
              <p className="text-danger mb-0" role="alert">
                {t(loc.geoError === "unavailable" ? "loc.geoUnavailable" : "loc.geoFailed")}
              </p>
            )}
            <button className="btn-ss btn-ss-primary w-100" type="submit">{t("services.apply")}</button>
          </form>
        </aside>

        <section>
          {selected && results.total > 0 && pricing && (
            <div className="unlock-bar">
              <div>
                <strong>{t("services.unlockBar", { n })}</strong>
                <p>{t("services.unlockBarSub", { price })}</p>
              </div>
              <button type="button" className="btn-ss btn-ss-accent" onClick={startUnlock}>
                {t("services.unlockBtn", { n, price })}
              </button>
            </div>
          )}
          {loc.gps && !results.fallback && results.nearest_landmark && (
            <div className="alert-ss info">
              {t("services.gpsMatch", {
                landmark: results.nearest_landmark,
                area: results.matched_area || loc.area || "",
                city: results.matched_city || loc.city,
              })}
            </div>
          )}
          {results.fallback && (
            <>
              <div className="alert-ss info">
                {t("services.nearbyFallback", {
                  nearbyArea: results.matched_area,
                  city: results.matched_city || loc.city,
                  landmark: results.nearest_landmark,
                })}
              </div>
              {results.items[0] && (
                <div className="alert-ss ok" role="status">
                  {t("services.nearestVendor", {
                    name: results.items[0].business_name,
                    distance: results.items[0].distance_km,
                  })}
                </div>
              )}
            </>
          )}
          {loc.gps && !loading && results.total === 0 && (
            <div className="alert-ss info">{t("services.noGpsMatches")}</div>
          )}
          <p className="fw-semibold mb-3">{t("services.count", { n: results.total })}</p>

          {!loading && results.items.length === 0 && (
            <div className="empty-state">
              <h3>{t("services.none")}</h3>
              <p>{t("services.noneHint")}</p>
            </div>
          )}
          {results.items.map((v) => <VendorCard key={v.id} vendor={v} unlocked={unlockedIds.has(v.id)} />)}

          {hasMore && (
            <div className="text-center mt-3">
              <button className="btn-ss btn-ss-ghost" disabled={loading} onClick={() => load(results.page + 1)}>
                {loading ? t("common.loading") : t("common.more")}
              </button>
            </div>
          )}
        </section>
      </div>

      {checkout && selected && (
        <CheckoutModal
          pricing={pricing}
          scope={{
            service_id: selected.id,
            service_name: catName(selected, lang),
            city: (loc.gps || results.fallback) ? (results.matched_city || loc.city) : loc.city,
            area: (loc.gps || results.fallback) ? (results.matched_area || loc.area) : loc.area,
          }}
          onClose={() => setCheckout(false)}
          onDone={() => { setUnlockedIds(new Set()); load(1); }}
        />
      )}
    </div>
  );
}
