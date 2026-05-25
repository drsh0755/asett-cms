import { useEffect, useRef, useState } from "react";
import { Button, TextField, Alert } from "@cmsgov/design-system";
import { api, ApiError } from "../api.js";
import { setAccessToken } from "../auth.js";
import "../wizard/EmailVerificationModal.css";

// Reviewer MFA modal. Opens when the login form's POST /auth/login returns
// a challenge_id. User pastes the 6-digit code from MailHog (in the demo
// environment). On verify success, stores the access token and fires
// onVerified so the parent can navigate to the dashboard.
//
// We reuse EmailVerificationModal's CSS for consistent dialog styling.

export default function MfaModal({ isOpen, challengeId, email, onClose, onVerified }) {
  const [code, setCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const firstFieldRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      setCode("");
      setSubmitting(false);
      setError(null);
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const handler = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handler);
    const t = setTimeout(() => firstFieldRef.current?.focus(), 50);
    return () => {
      document.removeEventListener("keydown", handler);
      clearTimeout(t);
    };
  }, [isOpen, onClose]);

  useEffect(() => {
    if (!isOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [isOpen]);

  if (!isOpen) return null;

  async function handleVerify(e) {
    e.preventDefault();
    setError(null);
    const trimmed = code.trim();
    if (!/^\d{6}$/.test(trimmed)) {
      setError("Please enter the 6-digit code from your email.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.auth.verifyMfa(challengeId, trimmed);
      setAccessToken(res.access_token);
      onVerified(res);
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Verification failed. Please try again.";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      className="asett-modal-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="asett-modal ds-base"
        role="dialog"
        aria-modal="true"
        aria-labelledby="mfa-modal-title"
      >
        <div className="asett-modal__header">
          <h2 id="mfa-modal-title" className="ds-h3 ds-u-margin--0">
            Two-factor verification
          </h2>
          <button
            type="button"
            className="asett-modal__close"
            aria-label="Close dialog"
            onClick={onClose}
          >
            &times;
          </button>
        </div>
        <div className="asett-modal__body">
          {error && (
            <Alert variation="error" className="ds-u-margin-bottom--2">
              {error}
            </Alert>
          )}

          <form onSubmit={handleVerify}>
            <p className="ds-u-margin-top--0">
              We sent a 6-digit code to <strong>{email}</strong>. Enter the
              code below to finish signing in.
            </p>
            <TextField
              inputRef={firstFieldRef}
              name="code"
              label="Verification code"
              value={code}
              onChange={(e) =>
                setCode(e.target.value.replace(/\D/g, "").slice(0, 6))
              }
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="\d{6}"
              maxLength={6}
              required
            />
            <div className="asett-modal__actions">
              <Button
                type="button"
                variation="ghost"
                onClick={onClose}
                disabled={submitting}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variation="solid"
                disabled={submitting || code.length !== 6}
              >
                {submitting ? "Verifying\u2026" : "Verify and sign in"}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
