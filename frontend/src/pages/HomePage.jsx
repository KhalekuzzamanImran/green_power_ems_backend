import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { PageIntro } from "../components/PageIntro";
import { Notice } from "../components/Notice";
import { request } from "../lib/api";
import { useAuth } from "../state/AuthContext";

export function HomePage() {
  const { isAuthenticated, user } = useAuth();
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");

  useEffect(() => {
    async function loadHealth() {
      try {
        const data = await request("/health/", { method: "GET" });
        setHealth(data);
      } catch (error) {
        setHealthError(error.message);
      }
    }

    loadHealth();
  }, []);

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Unified access layer"
        title="A front-end control room for your EMS backend"
        description="This portal covers registration, email verification, login, profile updates, password recovery, session management, health checks, and direct links to your generated API documentation."
        actions={
          <>
            <Link to={isAuthenticated ? "/workspace" : "/login"} className="button primary">
              {isAuthenticated ? "Open Workspace" : "Start Login"}
            </Link>
            <Link to="/register" className="button ghost">
              Create Account
            </Link>
          </>
        }
      />

      <div className="metric-grid">
        <article className="metric-card">
          <span className="eyebrow">Identity</span>
          <h3>{isAuthenticated ? user?.email : "Guest session"}</h3>
          <p>
            {isAuthenticated
              ? user?.is_verified
                ? "Your account is verified and ready for API access."
                : "Your account is signed in but still waiting on verification."
              : "Use the portal to authenticate against the Django backend."}
          </p>
        </article>

        <article className="metric-card accent">
          <span className="eyebrow">Health</span>
          <h3>{health ? health.status : "Pending"}</h3>
          <p>{health ? `Database status: ${health.database}` : "Checking backend availability now."}</p>
          <Notice variant={healthError ? "error" : "success"}>{healthError || "Backend health probe succeeded."}</Notice>
        </article>

        <article className="metric-card">
          <span className="eyebrow">Docs</span>
          <h3>Swagger + ReDoc</h3>
          <p>Keep the human workflows and machine docs side by side during testing.</p>
          <div className="inline-links">
            <a href="/api/docs/" target="_blank" rel="noreferrer">
              Swagger
            </a>
            <a href="/api/redoc/" target="_blank" rel="noreferrer">
              ReDoc
            </a>
            <a href="/api/schema/" target="_blank" rel="noreferrer">
              Schema
            </a>
          </div>
        </article>
      </div>

      <div className="two-column">
        <article className="panel">
          <span className="eyebrow">Supported flows</span>
          <h2>Everything exposed by the backend is reachable here</h2>
          <div className="coverage-grid">
            <div className="coverage-item">
              <strong>Registration</strong>
              <p>Sign-up flow, verification resend, and token-based email confirmation.</p>
            </div>
            <div className="coverage-item">
              <strong>Session lifecycle</strong>
              <p>JWT login, background refresh, single logout, and logout-all invalidation.</p>
            </div>
            <div className="coverage-item">
              <strong>Account recovery</strong>
              <p>Password reset request and confirmation screens aligned to backend payloads.</p>
            </div>
            <div className="coverage-item">
              <strong>Profile workspace</strong>
              <p>Profile read/update, password change, session controls, and health checks.</p>
            </div>
          </div>
        </article>

        <article className="panel spotlight">
          <span className="eyebrow">Recommended path</span>
          <h2>Use the portal like an operator console</h2>
          <ol className="step-list">
            <li>Create a user or sign in from the backend admin.</li>
            <li>Request or confirm email verification with the exact API token flow.</li>
            <li>Log in and let the app manage token refresh automatically.</li>
            <li>Use the workspace to update profile data, rotate passwords, and revoke sessions.</li>
          </ol>
        </article>
      </div>
    </div>
  );
}
