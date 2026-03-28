import { useState } from "react";

import { FormField } from "../components/FormField";
import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

export function VerificationRequestPage() {
  const { requestVerificationEmail } = useAuth();
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState({ kind: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setStatus({ kind: "", message: "" });

    try {
      const result = await requestVerificationEmail(email);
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
        eyebrow="Verification relay"
        title="Resend a verification link"
        description="Use this when the account exists but cannot log in because email confirmation is still pending."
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
            {status.message || "The backend returns the same message whether or not the account exists."}
          </Notice>
          <div className="form-actions">
            <button type="submit" className="button primary" disabled={isSubmitting}>
              {isSubmitting ? "Sending..." : "Resend verification"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
