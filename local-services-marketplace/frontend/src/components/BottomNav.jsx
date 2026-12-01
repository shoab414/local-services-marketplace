import { NavLink } from "react-router-dom";
import { useAuth, useLang } from "../context.jsx";

export default function BottomNav() {
  const { t } = useLang();
  const { user } = useAuth();
  return (
    <nav className="bottom-nav" aria-label="Primary">
      <NavLink to="/" end><i className="bi bi-house" aria-hidden="true" /><span>{t("nav.home")}</span></NavLink>
      <NavLink to="/services"><i className="bi bi-grid-3x3-gap" aria-hidden="true" /><span>{t("nav.services")}</span></NavLink>
      <NavLink to="/dashboard#unlocked"><i className="bi bi-unlock" aria-hidden="true" /><span>{t("nav.unlocked")}</span></NavLink>
      <NavLink to={user ? "/dashboard" : "/login"}><i className="bi bi-person-circle" aria-hidden="true" /><span>{t("nav.account")}</span></NavLink>
    </nav>
  );
}
