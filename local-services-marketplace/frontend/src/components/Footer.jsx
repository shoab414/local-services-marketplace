import { Link } from "react-router-dom";
import { useLang } from "../context.jsx";

export default function Footer() {
  const { t, lang, setLang } = useLang();
  return (
    <footer className="site-footer">
      <div className="container-wide">
        <div className="footer-grid">
          <div>
            <div className="brand" style={{ color: "#fff" }}>
              <span className="brand-mark" /><span className="brand-name" style={{ color: "#fff" }}>SewaSetu</span>
            </div>
            <p style={{ marginTop: 12, maxWidth: "40ch" }}>{t("brand.tagline")}</p>
            <p style={{ fontSize: ".88rem" }}>{t("footer.note")}</p>
          </div>
          <div className="footer-links">
            <strong style={{ color: "#fff" }}>{t("footer.quick")}</strong>
            <Link to="/services">{t("nav.services")}</Link>
            <Link to="/register?role=vendor">{t("vendorBand.cta")}</Link>
          </div>
          <div className="footer-links">
            <strong style={{ color: "#fff" }}>{t("footer.company")}</strong>
            <a href="#">{t("footer.about")}</a>
            <a href="#">{t("footer.contact")}</a>
          </div>
          <div className="footer-links">
            <strong style={{ color: "#fff" }}>{t("footer.support")}</strong>
            <a href="#">{t("footer.help")}</a>
            <a href="#">{t("footer.terms")}</a>
            <a href="#">{t("footer.privacy")}</a>
          </div>
        </div>
        <div className="footer-bottom">
          <span>{t("footer.copy")}</span>
          <span className="lang-toggle" style={{ borderColor: "#33423c" }}>
            <button type="button" aria-pressed={lang === "en"} onClick={() => setLang("en")}
              style={{ background: "#26332e", color: "#e6eeea" }}>English</button>
            <button type="button" aria-pressed={lang === "hi"} onClick={() => setLang("hi")}
              style={{ background: "#26332e", color: "#e6eeea" }}>हिन्दी</button>
          </span>
        </div>
      </div>
    </footer>
  );
}
