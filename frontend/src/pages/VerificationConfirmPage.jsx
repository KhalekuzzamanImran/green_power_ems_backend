import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { Notice } from "../components/Notice";
import { PageIntro } from "../components/PageIntro";
import { useAuth } from "../state/AuthContext";

export function VerificationConfirmPage() {
  const { confirmVerification } = useAuth();
  const [params] = useSearchParams();
  const [form, setForm] = useState({
    uid: params.get("uid") || "",
    token: params.get("token") || "",
  });
  const [status, setStatus] = useState({ kind: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [hasAutoSubmitted, setHasAutoSubmitted] = useState(false);

  useEffect(() => {
    if (params.get("uid") && params.get("token")) {
      setForm({ uid: params.get("uid") || "", token: params.get("token") || "" });
    }
  }, [params]);

  async function handleSubmit(event) {
    if (event) {
      event.preventDefault();
    }
    setIsSubmitting(true);
    setStatus({ kind: "", message: "" });

    try {
      const result = await confirmVerification(form.uid, form.token);
      setStatus({ kind: "success", message: result.message });
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      setIsSubmitting(false);
    }
  }

  useEffect(() => {
    if (!hasAutoSubmitted && form.uid && form.token) {
      setHasAutoSubmitted(true);
      handleSubmit();
    }
  }, [form.uid, form.token, hasAutoSubmitted]);

  return (
    <div className="stack">
      <PageIntro
        eyebrow="Token confirmation"
        title="Confirm email ownership"
        description="Opening the verification link automatically submits the token and completes the verification flow."
      />

      <div className="panel form-panel">
        <div className="form-grid">
          <Notice variant={status.kind || "info"}>
            {status.message ||
              (isSubmitting
                ? "Verifying your email address now..."
                : "Open the verification link from the email to complete account verification automatically.")}
          </Notice>
        </div>
      </div>
    </div>
  );
}
