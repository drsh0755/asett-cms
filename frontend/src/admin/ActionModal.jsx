import { useEffect, useRef, useState } from "react";
import { Button, TextField, Alert } from "@cmsgov/design-system";
import "../wizard/EmailVerificationModal.css";

// Shown when the reviewer clicks Approve / Deny / Needs More Info. Captures
// optional reviewer notes, then fires onConfirm(action, notes). Parent owns
// the actual API call so it can refresh the detail view on success.

const ACTION_LABELS = {
  approve: { title: "Approve for intake?", verb: "Approve", variation: "solid" },
  deny: { title: "Deny intake?", verb: "Deny", variation: "danger" },
  needs_more_info: {
    title: "Request more information?",
    verb: "Request info",
    variation: "solid",
  },
};

export default function ActionModal({
  isOpen,
  action,
  trackingId,
  onClose,
  onConfirm,
  submitting,
  error,
}) {
  const [notes, setNotes] = useState("");
  const firstFieldRef = useRef(null);

  useEffect(() => {
    if (isOpen) setNotes("");
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const handler = (e) => {
      if (e.key === "Escape" && !submitting) onClose();
    };
    document.addEventListener("keydown", handler);
    const t = setTimeout(() => firstFieldRef.current?.focus(), 50);
    return () => {
      document.removeEventListener("keydown", handler);
      clearTimeout(t);
    };
  }, [isOpen, onClose, submitting]);

  useEffect(() => {
    if (!isOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [isOpen]);

  if (!isOpen || !action) return null;
  const meta = ACTION_LABELS[action];

  return (
    <div
      className="asett-modal-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget && !submitting) onClose();
      }}
    >
      <div className="asett-modal ds-base" role="dialog" aria-modal="true">
        <div className="asett-modal__header">
          <h2 className="ds-h3 ds-u-margin--0">{meta.title}</h2>
          <button
            type="button"
            className="asett-modal__close"
            aria-label="Close dialog"
            onClick={onClose}
            disabled={submitting}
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

          <p className="ds-u-margin-top--0">
            You&rsquo;re about to <strong>{meta.verb.toLowerCase()}</strong>{" "}
            complaint <strong>{trackingId}</strong>. Add a note to record the
            reason (optional, visible in the status history).
          </p>

          <TextField
            inputRef={firstFieldRef}
            name="notes"
            label="Reviewer notes"
            multiline
            rows={4}
            maxLength={2000}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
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
              type="button"
              variation={meta.variation}
              onClick={() => onConfirm(action, notes.trim())}
              disabled={submitting}
            >
              {submitting ? "Submitting\u2026" : meta.verb}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
