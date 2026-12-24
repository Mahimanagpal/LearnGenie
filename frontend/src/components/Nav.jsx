import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

const TABS = [
  { to: "/", label: "Dashboard" },
  { to: "/recommendations", label: "Recommendations" },
  { to: "/skill-gap", label: "Skill Gap" },
  { to: "/roadmap", label: "Roadmap" },
  { to: "/videos", label: "Videos" },
  { to: "/library", label: "Library" },
];

export default function Nav() {
  const { token, user, logout } = useAuth();
  const navigate = useNavigate();
  const { theme, toggle } = useTheme();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="navbar">
      <div className="brand-block">
        <div className="brand">
          <div className="logo">🧞</div>
          <div>
            <h1 style={{ marginBottom: 0 }}>LearnGenie</h1>
            <div className="sub" style={{ marginTop: 0 }}>AI-powered course &amp; roadmap recommender</div>
          </div>
        </div>
        <button className="ghost small theme-toggle" onClick={toggle}
                aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
                title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}>
          {theme === "dark" ? "☀️ Light mode" : "🌙 Dark mode"}
        </button>
      </div>
      <div className="tabs">
        {token &&
          TABS.map((t) => (
            <NavLink
              key={t.to}
              to={t.to}
              end={t.to === "/"}
              className={({ isActive }) => "tab" + (isActive ? " active" : "")}
            >
              {t.label}
            </NavLink>
          ))}
        {token && user?.role === "admin" && (
          <NavLink to="/admin" className={({ isActive }) => "tab" + (isActive ? " active" : "")}>
            Admin
          </NavLink>
        )}
      </div>

      <div className="nav-account">
        {token ? (
          <button className="ghost small" onClick={handleLogout}>
            Logout{user ? ` (${user.name})` : ""}
          </button>
        ) : (
          <NavLink to="/login" className={({ isActive }) => "tab" + (isActive ? " active" : "")}>
            Login
          </NavLink>
        )}
      </div>
    </div>
  );
}
