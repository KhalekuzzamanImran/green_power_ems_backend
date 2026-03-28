import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [status, setStatus] = useState({ kind: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  function handleChange(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setStatus({ kind: "", message: "" });

    try {
      await login(form.email, form.password);
      navigate(location.state?.from || "/workspace");
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="stack">
      <PageIntro
        eyebrow="JWT access"
        title="Sign in to the EMS workspace"
        description="Authenticate with the backend, receive access and refresh tokens, and let the portal maintain the session state for you."
      />

      <div className="panel form-panel">
        <form className="form-grid" onSubmit={handleSubmit}>
          <FormField
            label="Email address"
            name="email"
            type="email"
            value={form.email}
            onChange={handleChange}
            placeholder="operator@example.com"
            required
            autoComplete="email"
          />
          <FormField
            label="Password"
            name="password"
            type="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Enter your password"
            required
            autoComplete="current-password"
          />
          <Notice variant={status.kind || "info"}>
            {status.message || "Accounts must be verified before API login succeeds."}
          </Notice>
          <div className="form-actions">
            <button type="submit" className="button primary" disabled={isSubmitting}>
              {isSubmitting ? "Signing in..." : "Sign in"}
            </button>
            <Link to="/password/reset/request" className="button ghost">
              Forgot password
            </Link>
            <Link to="/verify-email/request" className="text-link">
              Resend verification email
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}
