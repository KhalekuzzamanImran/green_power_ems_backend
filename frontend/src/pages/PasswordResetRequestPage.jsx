import { useState } from "react";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

export function PasswordResetRequestPage() {
  const { requestPasswordReset } = useAuth();
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState({ kind: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setStatus({ kind: "", message: "" });

    try {
      const result = await requestPasswordReset(email);
      setStatus({ kind: "success", message: result.message });
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Password recovery"
        title="Request a reset link"
        description="This calls the password reset request endpoint and lets the backend send instructions to the account owner."
      />

      <div className="panel form-panel">
        <form className="form-grid" onSubmit={handleSubmit}>
          <FormField
            label="Email address"
            name="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="operator@example.com"
            required
            autoComplete="email"
          />
          <Notice variant={status.kind || "info"}>
            {status.message || "The backend intentionally responds generically for existing and non-existing accounts."}
          </Notice>
          <div className="form-actions">
            <button type="submit" className="button primary" disabled={isSubmitting}>
              {isSubmitting ? "Sending..." : "Send reset request"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
