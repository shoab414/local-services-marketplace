import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { I18N } from "./i18n.js";
import { api, session } from "./api.js";

/* ---------- Language ---------- */
const LangCtx = createContext(null);

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(localStorage.getItem("ss_lang") || "en");
  const setLang = (l) => {
    localStorage.setItem("ss_lang", l);
    setLangState(l);
  };
  const t = useCallback(
    (key, vars) => {
      const dict = I18N[lang] || I18N.en;
      let text = dict[key] !== undefined ? dict[key] : I18N.en[key] !== undefined ? I18N.en[key] : key;
      if (vars) Object.keys(vars).forEach((k) => { text = text.split(`{${k}}`).join(vars[k]); });
      return text;
    },
    [lang]
  );
  return <LangCtx.Provider value={{ lang, setLang, t }}>{children}</LangCtx.Provider>;
}
export const useLang = () => useContext(LangCtx);
export const catName = (service, lang) => (lang === "hi" ? service.name_hi : service.name_en);

/* ---------- Auth ---------- */
const AuthCtx = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(session.user());
  const loginWith = (data) => {
    session.save(data.access_token, data.user);
    setUser(data.user);
  };
  const logout = () => {
    session.clear();
    setUser(null);
  };
  return <AuthCtx.Provider value={{ user, loginWith, logout }}>{children}</AuthCtx.Provider>;
}
export const useAuth = () => useContext(AuthCtx);

/* ---------- Location (top-left picker) ---------- */
const LocCtx = createContext(null);

export function LocationProvider({ children }) {
  const { lang } = useLang();
  const [state, setState] = useState({
    cities: [], city: null, area: null, gps: null, nearestLandmark: null, osmLandmark: null,
    landmarkLoading: false, landmarkError: null,
    loaded: false, error: null, geoError: null, locating: false,
  });

  useEffect(() => {
    api("/api/services/locations/list", { auth: false })
      .then((res) => {
        const savedCity = localStorage.getItem("ss_city");
        const city = res.cities.find((c) => c.name === savedCity);
        const saved = localStorage.getItem("ss_area");
        setState((s) => ({
          ...s,
          cities: res.cities,
          city: s.gps ? s.city : (city ? city.name : null),
          area: s.gps ? s.area : (city && city.areas.includes(saved) ? saved : null),
          loaded: true,
          error: null,
        }));
      })
      .catch((e) => setState((s) => ({ ...s, loaded: true, error: e.message })));
  }, []);

  const setArea = useCallback((area, city) => {
    const nextCity = city || state.city;
    localStorage.setItem("ss_area", area);
    localStorage.setItem("ss_city", nextCity);
    setState((s) => ({
      ...s, city: nextCity, area, gps: null, nearestLandmark: null, osmLandmark: null,
      landmarkLoading: false, landmarkError: null, geoError: null, locating: false,
    }));
  }, [state.city]);

  const setCity = useCallback((city) => {
    localStorage.setItem("ss_city", city);
    localStorage.removeItem("ss_area");
    setState((s) => ({
      ...s, city, area: null, gps: null, nearestLandmark: null, osmLandmark: null,
      landmarkLoading: false, landmarkError: null, geoError: null, locating: false,
    }));
  }, []);

  const useCurrentLocation = useCallback(() => {
    if (!navigator.geolocation) {
      setState((s) => ({ ...s, geoError: "unavailable", locating: false }));
      const error = new Error("Geolocation is unavailable.");
      error.name = "GeolocationUnavailable";
      return Promise.reject(error);
    }

    setState((s) => ({ ...s, geoError: null, locating: true }));
    return new Promise((resolve, reject) => {
      navigator.geolocation.getCurrentPosition(
        ({ coords }) => {
          const gps = { latitude: coords.latitude, longitude: coords.longitude };
          setState((s) => ({
            ...s, gps, area: null, nearestLandmark: null, osmLandmark: null,
            landmarkLoading: true, landmarkError: null, geoError: null, locating: false,
          }));
          resolve(gps);
          api("/api/services/locations/landmark", {
            method: "POST",
            auth: false,
            body: { ...gps, language: lang },
          }).then(
            ({ landmark }) => {
              setState((s) => {
                if (s.gps?.latitude !== gps.latitude || s.gps?.longitude !== gps.longitude) return s;
                return {
                  ...s,
                  osmLandmark: landmark || null,
                  landmarkLoading: false,
                  landmarkError: landmark ? null : "not_found",
                };
              });
            },
            (error) => {
              setState((s) => {
                if (s.gps?.latitude !== gps.latitude || s.gps?.longitude !== gps.longitude) return s;
                return {
                  ...s,
                  landmarkLoading: false,
                  landmarkError: "lookup_failed",
                };
              });
            },
          );
        },
        () => {
          setState((s) => ({ ...s, geoError: "failed", locating: false }));
          reject(new Error("Could not access the current location."));
        },
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
      );
    });
  }, [lang]);

  const setGpsResolvedLocation = useCallback((city, area, landmark) => {
    setState((s) => {
      if (s.city === city && s.area === area && s.nearestLandmark === landmark) return s;
      if (city && area) {
        localStorage.setItem("ss_city", city);
        localStorage.setItem("ss_area", area);
      }
      return {
        ...s,
        city: city || s.city,
        area: area || null,
        nearestLandmark: landmark || null,
      };
    });
  }, []);

  return (
    <LocCtx.Provider value={{ ...state, setArea, setCity, useCurrentLocation, setGpsResolvedLocation }}>
      {children}
    </LocCtx.Provider>
  );
}
export const useLoc = () => useContext(LocCtx);
