import { useEffect } from "react";
import { useOutletContext, Link, Navigate } from "react-router-dom";
import { Button } from "@cmsgov/design-system";
import { useWizard } from "../WizardContext.jsx";
import { clearGuestToken } from "../../auth.js";

// Confirmation screen — displayed after a successful submission. Reads the
// tracking ID and other details from wizard state's `submission` slot,
// populated by Step 6 on a successful POST.
//
// If a user lands here without a submission in state (URL manipulation,
// page refresh), bounce them back to step 1 — there's nothing to confirm.

export default function Step7Confirmation() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const submission = state.submission;

  // The button bar is hidden on this step by WizardLayout; canGoNext is moot.
  useEffect(() => {
    setStepHandle({ canGoNext: false, onAttemptNext: null });
  }, [setStepHandle]);

  // No submission to confirm -> redirect to start. Happens on refresh.
  if (!submission) {
    return <Navigate to="/file-a-complaint/start" replace />;
  }

  function handleFileAnother() {
    // Wipe everything: wizard state and guest token. Next complaint must
    // re-verify email (a new 30-min session).
    actions.reset();
    clearGuestToken();
  }

  return (
    <div className="ds-l-row">
      <div className="ds-l-col--12 ds-l-md-col--10">
        <div className="ds-c-alert ds-c-alert--success ds-u-margin-bottom--3">
          <div className="ds-c-alert__body">
            <h2 className="ds-c-alert__heading">
              Complaint Submitted Successfully
            </h2>
            <p className="ds-c-alert__text ds-u-margin--0">
              Thank you for your submission.
            </p>
          </div>
        </div>

        <div className="ds-u-padding--3 ds-u-fill--background ds-u-border--1 ds-u-radius ds-u-margin-bottom--3">
          <p className="ds-u-margin--0 ds-u-color--muted ds-u-font-size--sm">
            Complaint Reference Number
          </p>
          <p className="ds-u-margin-top--1 ds-u-margin-bottom--0 ds-u-font-weight--bold" style={{ fontSize: "1.5rem" }}>
            {submission.tracking_id}
          </p>
        </div>

        <p>
          Thank you for submitting your complaint through the CMS Automated
          Complaint System for compliance with the Health Insurance
          Portability and Accountability Act of 1996 (HIPAA) and the
          Administrative Simplification Provisions of the Affordable Care
          Act of 2010 (ACA). Your submission has been received by the
          Centers for Medicare &amp; Medicaid Services (CMS) on behalf of
          the U.S. Department of Health and Human Services (HHS).
        </p>

        <p>
          The Enforcement Team will review your complaint and will contact
          you to provide a status update.
        </p>

        <p>
          Should additional clarification be required, we will reach out to
          you by phone, email, or letter. Please note: if your complaint
          falls under the HIPAA Privacy Rule, it will be referred to the
          Office for Civil Rights (OCR) and closed from our system. For
          questions, email us at{" "}
          <a href="mailto:HIPAAComplaint@cms.hhs.gov">
            HIPAAComplaint@cms.hhs.gov
          </a>
          .
        </p>

        <p className="ds-u-color--muted">
          Please save your Complaint Reference Number above. You&rsquo;ll
          need it for any future correspondence about this complaint.
        </p>

        <div className="ds-u-margin-top--4 ds-u-display--flex" style={{ gap: "0.5rem" }}>
          <Link to="/" className="ds-c-button">
            Done
          </Link>
          <Link
            to="/file-a-complaint"
            className="ds-c-button ds-c-button--solid"
            onClick={handleFileAnother}
          >
            File Another Complaint
          </Link>
        </div>
      </div>
    </div>
  );
}