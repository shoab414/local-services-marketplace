import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context.jsx";

/* Route guard. The backend still checks every request; this only controls what the page shows. */
export default function RequireAuth({ role, children }) {
  const { user } = useAuth();
  const here = useLocation();
  if (!user) {
    const next = encodeURIComponent(here.pathname + here.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  if (role && user.role !== role) return <Navigate to="/dashboard" replace />;
  return children;
}
