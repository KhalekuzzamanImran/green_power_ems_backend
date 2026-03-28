import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import { ProtectedRoute } from "./components/ProtectedRoute";
import { useAuth } from "./state/AuthContext";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { VerificationRequestPage } from "./pages/VerificationRequestPage";
import { VerificationConfirmPage } from "./pages/VerificationConfirmPage";
import { PasswordResetRequestPage } from "./pages/PasswordResetRequestPage";
import { PasswordResetConfirmPage } from "./pages/PasswordResetConfirmPage";
import { WorkspacePage } from "./pages/WorkspacePage";

const publicLinks = [
  { to: "/", label: "Overview" },
  { to: "/login", label: "Login" },
  { to: "/register", label: "Register" },
  { to: "/verify-email/request", label: "Verify" },
  { to: "/password/reset/request", label: "Reset" },
];

const docsLinks = [
  { href: "/api/docs/", label: "Swagger" },
  { href: "/api/redoc/", label: "ReDoc" },
  { href: "/api/schema/", label: "OpenAPI" },
  { href: "/admin/", label: "Admin" },
];

export default function App() {
  const { isAuthenticated, logout, isBootstrapping, user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const navigationLinks = isAuthenticated
    ? [{ to: "/workspace", label: "Workspace" }]
    : publicLinks;

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="app-shell">
      <div className="ambient ambient-left" />
      <div className="ambient ambient-right" />
      <header className="topbar">
        <Link to={isAuthenticated ? "/workspace" : "/"} className="brand">
          <span className="brand-mark">GP</span>
          <span className="brand-copy">
            <strong>Green Power EMS</strong>
            <span>Control Portal</span>
          </span>
        </Link>

        <nav className="topnav">
          {navigationLinks.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) => (isActive ? "navlink active" : "navlink")}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="topbar-actions">
          {docsLinks.map((link) => (
            <a key={link.href} href={link.href} className="utility-link" target="_blank" rel="noreferrer">
              {link.label}
            </a>
          ))}
          {isAuthenticated ? (
            <button type="button" className="button ghost" onClick={handleLogout}>
              Sign out
            </button>
          ) : (
            <Link to="/login" className="button ghost">
              Sign in
            </Link>
          )}
        </div>
      </header>

      <main className="page-shell">
        <aside className="sidebar-card">
          {isAuthenticated ? (
            <>
              <div className="sidebar-head">
                <span className="eyebrow">Workspace Status</span>
                <h2>Current session</h2>
                <p>Authenticated access is active for the current operator.</p>
              </div>

              <div className="route-stack">
                <div className="route-card">
                  <span className="method">USER</span>
                  <code>{user?.email || "Active session"}</code>
                </div>
                <div className="route-card">
                  <span className="method">STATE</span>
                  <code>{user?.is_verified ? "Verified" : "Verification pending"}</code>
                </div>
                <div className="route-card">
                  <span className="method">AREA</span>
                  <code>{location.pathname}</code>
                </div>
              </div>
            </>
          ) : (
            <div className="sidebar-head">
              <span className="eyebrow">Portal Access</span>
              <h2>Public entry points</h2>
              <p>Use the login, registration, verification, and recovery flows to enter the protected workspace.</p>
            </div>
          )}

          <div className="sidebar-footer">
            <span className="eyebrow">{isAuthenticated ? "Operator" : "Session"}</span>
            {isBootstrapping ? (
              <p>Restoring saved session state...</p>
            ) : isAuthenticated ? (
              <>
                <p className="strong-line">{user?.email}</p>
                <p>{user?.is_verified ? "Verified account" : "Verification pending"}</p>
              </>
            ) : (
              <p className="muted-line">
                Not signed in. Public flows remain available from this portal.
              </p>
            )}
            {!isAuthenticated ? <p className="muted-line">Current route: {location.pathname}</p> : null}
          </div>
        </aside>

        <section className="content-shell">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={isAuthenticated ? <Navigate to="/workspace" replace /> : <LoginPage />} />
            <Route
              path="/register"
              element={isAuthenticated ? <Navigate to="/workspace" replace /> : <RegisterPage />}
            />
            <Route path="/verify-email/request" element={<VerificationRequestPage />} />
            <Route path="/verify-email/confirm" element={<VerificationConfirmPage />} />
            <Route path="/password/reset/request" element={<PasswordResetRequestPage />} />
            <Route path="/password/reset/confirm" element={<PasswordResetConfirmPage />} />
            <Route
              path="/workspace"
              element={
                <ProtectedRoute>
                  <WorkspacePage />
                </ProtectedRoute>
              }
            />
          </Routes>
        </section>
      </main>
    </div>
  );
}
