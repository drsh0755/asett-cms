import { useEffect, useRef, useState } from "react";
import { Button, TextField, Alert } from "@cmsgov/design-system";
import { api, ApiError } from "../api.js";
import { setGuestToken } from "../auth.js";
import "./EmailVerificationModal.css";

// Two-stage modal:
//   stage "email" -> user types email -> POST /guest/start-verification
//   stage "code"  -> user types 6-digit code -> POST /guest/verify-code
//                    -> on success, save guest JWT, fire onVerified(email), close.
//
// Custom dialog shell rather than CMSDS Dialog: gives us reliable control
// over focus, ESC, and styling without prop-archaeology.

export default function EmailVerificationModal({ isOpen, onClose, onVerified }) {
  const [stage, setStage] = useState("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [verificationId, setVerificationId] = useState(null);
  const [expiryMinutes, setExpiryMinutes] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);

  const dialogRef = useRef(null);
  const firstFieldRef = useRef(null);

  // Reset state every time the modal is opened (fresh start).
  useEffect(() => {
    if (isOpen) {
      setStage("email");
      setEmail("");
      setCode("");
      setVerificationId(null);
      setExpiryMinutes(null);
      setSubmitting(false);
      setError(null);
      setInfo(null);
    }
  }, [isOpen]);

  // ESC closes modal; focus the first input on open.
  useEffect(() => {
    if (!isOpen) return;
    const handler = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handler);
    // Move focus into the modal on next tick (after render).
    const t = setTimeout(() => firstFieldRef.current?.focus(), 50);
    return () => {
      document.removeEventListener("keydown", handler);
      clearTimeout(t);
    };
  }, [isOpen, stage, onClose]);

  // Lock body scroll while open.
  useEffect(() => {
    if (!isOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [isOpen]);

  if (!isOpen) return null;

  // --- Stage handlers ---

  async function handleSendCode(e) {
    e.preventDefault();
    setError(null);
    setInfo(null);
    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.guest.startVerification(email.trim());
      setVerificationId(res.verification_id);
      setExpiryMinutes(res.expiry_minutes);
      setStage("code");
    } catch (err) {
      setError(formatError(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleVerify(e) {
    e.preventDefault();
    setError(null);
    setInfo(null);
    const trimmed = code.trim();
    if (!/^\d{6}$/.test(trimmed)) {
      setError("Please enter the 6-digit code from your email.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.guest.verifyCode(verificationId, trimmed);
      setGuestToken(res.session_token);
      onVerified(res.email);
      onClose();
    } catch (err) {
      setError(formatError(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    setError(null);
    setInfo(null);
    setSubmitting(true);
    try {
      const res = await api.guest.startVerification(email.trim());
      setVerificationId(res.verification_id);
      setExpiryMinutes(res.expiry_minutes);
      setCode("");
      setInfo("A new code has been sent to your email.");
    } catch (err) {
      setError(formatError(err));
    } finally {
      setSubmitting(false);
    }
  }

  function handleChangeEmail() {
    setStage("email");
    setCode("");
    setVerificationId(null);
    setError(null);
    setInfo(null);
  }

  return (
    <div
      className="asett-modal-backdrop"
      onClick={(e) => {
        // click outside dialog closes
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        className="asett-modal ds-base"
        role="dialog"
        aria-modal="true"
        aria-labelledby="email-verify-title"
      >
        <div className="asett-modal__header">
          <h2 id="email-verify-title" className="ds-h3 ds-u-margin--0">
            {stage === "email" ? "Verify your email" : "Enter your code"}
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
          {info && (
            <Alert variation="success" className="ds-u-margin-bottom--2">
              {info}
            </Alert>
          )}

          {stage === "email" ? (
            <form onSubmit={handleSendCode}>
              <p className="ds-u-margin-top--0">
                We&rsquo;ll send a one-time code to your email. You&rsquo;ll
                use it to start your complaint.
              </p>
              <TextField
                inputRef={firstFieldRef}
                name="email"
                type="email"
                label="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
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
                  disabled={submitting || !email.trim()}
                >
                  {submitting ? "Sending\u2026" : "Send code"}
                </Button>
              </div>
            </form>
          ) : (
            <form onSubmit={handleVerify}>
              <p className="ds-u-margin-top--0">
                We sent a 6-digit code to{" "}
                <strong>{email}</strong>. It expires in {expiryMinutes ?? 10}{" "}
                minutes.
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
              <p className="ds-u-font-size--sm ds-u-margin-top--2">
                Didn&rsquo;t receive it?{" "}
                <button
                  type="button"
                  className="asett-linkbtn"
                  onClick={handleResend}
                  disabled={submitting}
                >
                  Resend code
                </button>{" "}
                or{" "}
                <button
                  type="button"
                  className="asett-linkbtn"
                  onClick={handleChangeEmail}
                  disabled={submitting}
                >
                  use a different email
                </button>
                .
              </p>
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
                  {submitting ? "Verifying\u2026" : "Verify"}
                </Button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}

function formatError(err) {
  if (err instanceof ApiError) {
    // Backend's detail field is the most useful message.
    return err.message || "Something went wrong. Please try again.";
  }
  if (err && err.message) return err.message;
  return "Network error. Please check your connection and try again.";
}
