import { useState } from "react";
import { Link } from "react-router-dom";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

const initialState = {
  email: "",
  first_name: "",
  last_name: "",
  password: "",
  password_confirm: "",
};

export function RegisterPage() {
  const { register } = useAuth();
  const [form, setForm] = useState(initialState);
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
      const result = await register(form);
      setStatus({ kind: "success", message: result.message });
      setForm(initialState);
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Registration"
        title="Create a clean account record"
        description="This form mirrors the backend registration serializer and immediately triggers the verification email workflow."
      />

      <div className="panel form-panel">
        <form className="form-grid two-up" onSubmit={handleSubmit}>
          <FormField
            label="First name"
            name="first_name"
            value={form.first_name}
            onChange={handleChange}
            placeholder="Imran"
          />
          <FormField
            label="Last name"
            name="last_name"
            value={form.last_name}
            onChange={handleChange}
            placeholder="Khan"
          />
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
          <div className="field field-span">
            <span>Passwords</span>
            <div className="split-inputs">
              <input
                className="input"
                name="password"
                type="password"
                value={form.password}
                onChange={handleChange}
                placeholder="Create password"
                required
                autoComplete="new-password"
              />
              <input
                className="input"
                name="password_confirm"
                type="password"
                value={form.password_confirm}
                onChange={handleChange}
                placeholder="Confirm password"
                required
                autoComplete="new-password"
              />
            </div>
          </div>
          <Notice variant={status.kind || "info"}>
            {status.message || "After registration the backend sends an email verification link."}
          </Notice>
          <div className="form-actions">
            <button type="submit" className="button primary" disabled={isSubmitting}>
              {isSubmitting ? "Creating account..." : "Register"}
            </button>
            <Link to="/login" className="button ghost">
              Back to sign in
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}
