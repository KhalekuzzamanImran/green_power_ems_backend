import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

const initialState = {
  uid: "",
  token: "",
  new_password: "",
  new_password_confirm: "",
};

export function PasswordResetConfirmPage() {
  const { confirmPasswordReset } = useAuth();
  const [params] = useSearchParams();
  const [form, setForm] = useState(initialState);
  const [status, setStatus] = useState({ kind: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    setForm((current) => ({
      ...current,
      uid: params.get("uid") || current.uid,
      token: params.get("token") || current.token,
    }));
  }, [params]);

  function handleChange(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    if (event) {
      event.preventDefault();
    }
    setIsSubmitting(true);
    setStatus({ kind: "", message: "" });

    try {
      const result = await confirmPasswordReset(form);
      setStatus({ kind: "success", message: result.message });
      setForm((current) => ({ ...current, new_password: "", new_password_confirm: "" }));
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Password reset"
        title="Set a new password"
        description="Open the reset link or paste the uid and token, then choose a new password that satisfies the backend validators."
      />

      <div className="panel form-panel">
        <form className="form-grid" onSubmit={handleSubmit}>
          <FormField
            label="UID"
            name="uid"
            value={form.uid}
            onChange={handleChange}
            placeholder="Base64-encoded user id"
            required
          />
          <FormField
            label="Token"
            name="token"
            value={form.token}
            onChange={handleChange}
            placeholder="Reset token"
            required
          />
          <div className="field field-span">
            <span>New password</span>
            <div className="split-inputs">
              <input
                className="input"
                name="new_password"
                type="password"
                value={form.new_password}
                onChange={handleChange}
                placeholder="New password"
                required
                autoComplete="new-password"
              />
              <input
                className="input"
                name="new_password_confirm"
                type="password"
                value={form.new_password_confirm}
                onChange={handleChange}
                placeholder="Confirm new password"
                required
                autoComplete="new-password"
              />
            </div>
          </div>
          <Notice variant={status.kind || "info"}>
            {status.message || "Completing this flow rotates the backend password and invalidates prior tokens."}
          </Notice>
          <div className="form-actions">
            <button type="submit" className="button primary" disabled={isSubmitting}>
              {isSubmitting ? "Updating..." : "Reset password"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
