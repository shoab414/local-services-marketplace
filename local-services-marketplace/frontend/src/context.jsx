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
  const [state, setState] = useState({ cities: [], city: "Haldwani", area: null, loaded: false, error: null });

  useEffect(() => {
    api("/api/services/locations/list", { auth: false })
      .then((res) => {
        const city = res.cities.find((c) => c.name === res.default_city) || res.cities[0];
        const saved = localStorage.getItem("ss_area");
        setState({
          cities: res.cities,
          city: city ? city.name : res.default_city,
          area: city ? (city.areas.includes(saved) ? saved : city.areas[0]) : null,
          loaded: true,
          error: null,
        });
      })
      .catch((e) => setState((s) => ({ ...s, loaded: true, error: e.message })));
  }, []);

  const setArea = (area) => {
    localStorage.setItem("ss_area", area);
    setState((s) => ({ ...s, area }));
  };
  return <LocCtx.Provider value={{ ...state, setArea }}>{children}</LocCtx.Provider>;
}
export const useLoc = () => useContext(LocCtx);
