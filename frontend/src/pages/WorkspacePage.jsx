import { useEffect, useState } from "react";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { request } from "../lib/api";
import { useAuth } from "../state/AuthContext";

export function WorkspacePage() {
  const {
    user,
    loadProfile,
    updateProfile,
    changePassword,
    refreshSession,
    logoutAll,
  } = useAuth();
  const [profile, setProfile] = useState({ first_name: "", last_name: "" });
  const [passwords, setPasswords] = useState({
    old_password: "",
    new_password: "",
    new_password_confirm: "",
  });
  const [health, setHealth] = useState(null);
  const [profileNotice, setProfileNotice] = useState({ kind: "", message: "" });
  const [passwordNotice, setPasswordNotice] = useState({ kind: "", message: "" });
  const [sessionNotice, setSessionNotice] = useState({ kind: "", message: "" });
  const [isProfileSaving, setIsProfileSaving] = useState(false);
  const [isPasswordSaving, setIsPasswordSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setProfile({
        first_name: user.first_name || "",
        last_name: user.last_name || "",
      });
    }
  }, [user]);

  useEffect(() => {
    async function hydrate() {
      try {
        await loadProfile();
      } catch {
        // The ProtectedRoute handles invalid sessions.
      }

      try {
        const data = await request("/health/", { method: "GET" });
        setHealth(data);
      } catch {
        setHealth({ status: "down", database: "down" });
      }
    }

    hydrate();
  }, []);

  function handleProfileChange(event) {
    setProfile((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function handlePasswordChange(event) {
    setPasswords((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submitProfile(event) {
    event.preventDefault();
    setIsProfileSaving(true);
    setProfileNotice({ kind: "", message: "" });

    try {
      const result = await updateProfile(profile);
      setProfileNotice({
        kind: "success",
        message: `Profile updated for ${result.email}.`,
      });
    } catch (error) {
      setProfileNotice({ kind: "error", message: error.message });
    } finally {
      setIsProfileSaving(false);
    }
  }

  async function submitPassword(event) {
    event.preventDefault();
    setIsPasswordSaving(true);
    setPasswordNotice({ kind: "", message: "" });

    try {
      const result = await changePassword(passwords);
      setPasswordNotice({ kind: "success", message: `${result.message} Please log in again.` });
      setPasswords({ old_password: "", new_password: "", new_password_confirm: "" });
    } catch (error) {
      setPasswordNotice({ kind: "error", message: error.message });
    } finally {
      setIsPasswordSaving(false);
    }
  }

  async function handleManualRefresh() {
    try {
      await refreshSession();
      setSessionNotice({ kind: "success", message: "Access token refreshed successfully." });
    } catch (error) {
      setSessionNotice({ kind: "error", message: error.message });
    }
  }

  async function handleLogoutAll() {
    try {
      const result = await logoutAll();
      setSessionNotice({ kind: "success", message: result.message });
    } catch (error) {
      setSessionNotice({ kind: "error", message: error.message });
    }
  }

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Protected workspace"
        title="Operate the authenticated backend surface"
        description="Monitor the current user, mutate profile data safely, refresh JWT sessions, rotate passwords, and test the logout-all invalidation flow."
      />

      <div className="metric-grid">
        <article className="metric-card">
          <span className="eyebrow">Account</span>
          <h3>{user?.full_name || user?.email}</h3>
          <p>{user?.email}</p>
          <p>{user?.is_verified ? "Verification complete" : "Verification pending"}</p>
        </article>
        <article className="metric-card accent">
          <span className="eyebrow">Health</span>
          <h3>{health?.status || "Pending"}</h3>
          <p>{health ? `Database: ${health.database}` : "Loading backend health snapshot."}</p>
        </article>
        <article className="metric-card">
          <span className="eyebrow">Docs</span>
          <h3>Reference surfaces</h3>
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
          <span className="eyebrow">Profile</span>
          <h2>Edit current user data</h2>
          <form className="form-grid" onSubmit={submitProfile}>
            <FormField
              label="First name"
              name="first_name"
              value={profile.first_name}
              onChange={handleProfileChange}
              placeholder="First name"
            />
            <FormField
              label="Last name"
              name="last_name"
              value={profile.last_name}
              onChange={handleProfileChange}
              placeholder="Last name"
            />
            <Notice variant={profileNotice.kind || "info"}>
              {profileNotice.message || "Email and verification status are read-only on the backend."}
            </Notice>
            <div className="form-actions">
              <button type="submit" className="button primary" disabled={isProfileSaving}>
                {isProfileSaving ? "Saving..." : "Save profile"}
              </button>
            </div>
          </form>
        </article>

        <article className="panel">
          <span className="eyebrow">Password rotation</span>
          <h2>Change credentials</h2>
          <form className="form-grid" onSubmit={submitPassword}>
            <FormField
              label="Current password"
              name="old_password"
              type="password"
              value={passwords.old_password}
              onChange={handlePasswordChange}
              placeholder="Current password"
              required
              autoComplete="current-password"
            />
            <div className="field field-span">
              <span>New password</span>
              <div className="split-inputs">
                <input
                  className="input"
                  name="new_password"
                  type="password"
                  value={passwords.new_password}
                  onChange={handlePasswordChange}
                  placeholder="New password"
                  required
                  autoComplete="new-password"
                />
                <input
                  className="input"
                  name="new_password_confirm"
                  type="password"
                  value={passwords.new_password_confirm}
                  onChange={handlePasswordChange}
                  placeholder="Confirm password"
                  required
                  autoComplete="new-password"
                />
              </div>
            </div>
            <Notice variant={passwordNotice.kind || "info"}>
              {passwordNotice.message || "Successful password changes invalidate existing JWTs."}
            </Notice>
            <div className="form-actions">
              <button type="submit" className="button primary" disabled={isPasswordSaving}>
                {isPasswordSaving ? "Updating..." : "Change password"}
              </button>
            </div>
          </form>
        </article>
      </div>

      <article className="panel">
        <span className="eyebrow">Session controls</span>
        <h2>Refresh or revoke access</h2>
        <Notice variant={sessionNotice.kind || "info"}>
          {sessionNotice.message || "Use refresh to extend access, or revoke every active session in one action."}
        </Notice>
        <div className="form-actions">
          <button type="button" className="button primary" onClick={handleManualRefresh}>
            Refresh access token
          </button>
          <button type="button" className="button ghost" onClick={handleLogoutAll}>
            Logout all sessions
          </button>
        </div>
      </article>
    </div>
  );
}
