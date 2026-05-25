import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Button, Alert } from "@cmsgov/design-system";
import { useWizard } from "../WizardContext.jsx";
import EmailVerificationModal from "../EmailVerificationModal.jsx";
import { getGuestToken } from "../../auth.js";

// Copy on this step mirrors the official ASETT sandbox closely. The sandbox's
// disclaimer and step list are the canonical source -- not paraphrased.

export default function Step1Start() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const [modalOpen, setModalOpen] = useState(false);

  // Step 1 may only proceed once the user has a verified email AND a guest
  // token in storage. The token is needed for Steps 2+ to call the API.
  const hasVerifiedEmail = !!state.verified_email;
  const hasToken = !!getGuestToken();
  const isReady = hasVerifiedEmail && hasToken;

  useEffect(() => {
    setStepHandle({ canGoNext: isReady, onAttemptNext: null });
  }, [setStepHandle, isReady]);

  function handleVerified(email) {
    actions.setVerifiedEmail(email);
  }

  return (
    <>
      <div className="ds-l-row">
        <div className="ds-l-col--12 ds-l-md-col--10">
          <p className="ds-text--lead">
            Administrative Simplification HIPAA Enforcement Program
          </p>

          <Alert variation="warn" className="ds-u-margin-top--3">
            <h3 className="ds-c-alert__heading">Disclaimer</h3>
            <p className="ds-c-alert__text ds-u-margin--0">
              If you file a complaint without registration, you will not be
              able to view your complaints, correspond electronically, or
              test transactions.
            </p>
          </Alert>

          <p className="ds-u-margin-top--4">
            The following is the list of steps you will take in order to
            file a complaint regarding HIPAA Transactions and Code Sets,
            Unique Identifiers, and/or Operating Rules. If you wish to file
            a Health Insurance Privacy complaint, please visit the{" "}
            <a
              href="https://www.hhs.gov/ocr/complaints/index.html"
              target="_blank"
              rel="noopener noreferrer"
            >
              Office for Civil Rights (OCR) website
            </a>
            .
          </p>

          <h2 className="ds-h3 ds-u-margin-top--4">
            Step 1: Identify the type of HIPAA/ACA complaint
          </h2>
          <p>Choose the complaint type related to the non-compliance issue.</p>

          <h2 className="ds-h3 ds-u-margin-top--3">
            Step 2: Describe the Violation
          </h2>
          <p>
            Provide details about the HIPAA/ACA non-compliance you are
            experiencing.
          </p>

          <h2 className="ds-h3 ds-u-margin-top--3">
            Step 3: Upload the Transaction and Describe the Transaction Issue
          </h2>
          <p>
            Select one or more concerns regarding the HIPAA-standard
            transaction in question.
          </p>

          <h2 className="ds-h3 ds-u-margin-top--3">
            Step 4: Complainant Information
          </h2>
          <p>
            Enter your details so CMS can communicate investigation results.
          </p>

          <h2 className="ds-h3 ds-u-margin-top--3">
            Step 5: Filed-Against Entity (FAE) Information
          </h2>
          <p>
            Specify the entity responsible, along with any associated
            business entities operating on its behalf.
          </p>

          <h2 className="ds-h3 ds-u-margin-top--3">
            Step 6: Review and Submit
          </h2>
          <p>
            Verify all provided information before submitting the allegation
            for processing.
          </p>

          <p className="ds-u-margin-top--4">
            Please review all the information entered to ensure accuracy
            and completeness before submitting your allegation to CMS.
            Once submitted, CMS will assess the complaint, review the
            provided details, and respond accordingly.
          </p>
          <p className="ds-u-color--muted">
            Select the <strong>Get Started</strong> option to begin.
          </p>

          <div className="ds-u-margin-top--4">
            {isReady ? (
              <Alert variation="success">
                <p className="ds-c-alert__text ds-u-margin--0">
                  Email verified as <strong>{state.verified_email}</strong>.
                  Click <em>Next</em> to continue.
                </p>
              </Alert>
            ) : (
              <Button
                variation="solid"
                size="big"
                onClick={() => setModalOpen(true)}
              >
                Get Started
              </Button>
            )}
          </div>
        </div>
      </div>

      <EmailVerificationModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onVerified={handleVerified}
      />
    </>
  );
}
