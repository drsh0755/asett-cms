import { useEffect, useState, useCallback } from "react";
import { Outlet, useNavigate, useLocation, Navigate } from "react-router-dom";
import { WizardProvider, useWizard } from "./WizardContext.jsx";
import StepIndicator from "./StepIndicator.jsx";
import ButtonBar from "./ButtonBar.jsx";
import ErrorBoundary from "../components/ErrorBoundary.jsx";
import {
  STEPS,
  FIRST_STEP_SLUG,
  stepBySlug,
  stepIndexBySlug,
  nextStepSlug,
  prevStepSlug,
} from "./stepConfig.js";

// WizardLayout is the parent route for /file-a-complaint/*.
// It renders the step indicator and the active step (via <Outlet>) inside a
// shared frame. The actual step components live under steps/ and read state
// from WizardContext.
//
// Navigation rules:
//   - On mount: if user lands on a step beyond highest_step_reached_index,
//     redirect them back to the highest allowed step. Prevents URL-bar
//     jumping past completed work.
//   - Previous: always allowed except on Step 1.
//   - Next: each step exposes a "canGoNext" via a callback registered on
//     mount. WizardLayout reads this when Next is clicked. Steps own their
//     own validation; this layout only orchestrates.
//   - Submit (Step 6): handled by the step itself, not by Next. Step 7 is
//     reached only as a result of successful submission, not via Next.

function WizardLayoutInner() {
  const location = useLocation();
  const navigate = useNavigate();
  const { state, actions } = useWizard();

  // Pathname looks like "/file-a-complaint/<slug>". Pull the trailing segment.
  const segments = location.pathname.split("/").filter(Boolean);
  const stepSlug = segments[1] || null;

  const step = stepSlug ? stepBySlug(stepSlug) : null;
  const currentIndex = step ? stepIndexBySlug(stepSlug) : -1;

  // Each step component can override "can proceed" by calling setStepHandle.
  // Default is `canGoNext: true` so navigation works through stub steps
  // before validation is wired up. A step with validation should call
  // setStepHandle({ canGoNext: false }) on mount and flip it to true when
  // its required fields are populated.
  //
  // onAttemptNext lets a step intercept Next (e.g. call the API and only
  // advance on success). If it returns falsy, navigation is cancelled.
  const [stepHandle, setStepHandle] = useState({
    canGoNext: true,
    onAttemptNext: null,
  });

  // Gate forward navigation: can't be on a step further than user has reached.
  useEffect(() => {
    if (currentIndex < 0) return;
    if (currentIndex > state.highest_step_reached_index) {
      const allowed = STEPS[state.highest_step_reached_index].slug;
      navigate(`/file-a-complaint/${allowed}`, { replace: true });
      return;
    }
    actions.markStepReached(currentIndex);
  }, [currentIndex, state.highest_step_reached_index, navigate, actions]);

  // NOTE: We deliberately do NOT reset stepHandle when stepSlug changes.
  // Earlier we tried that to clear "stale" state from previous steps, but
  // because React fires child effects BEFORE parent effects, the reset
  // ran AFTER the new step's setStepHandle call and clobbered it. Each
  // step component is responsible for calling setStepHandle on mount.

  const handlePrev = useCallback(() => {
    if (!stepSlug) return;
    const prev = prevStepSlug(stepSlug);
    if (prev) navigate(`/file-a-complaint/${prev}`);
  }, [stepSlug, navigate]);

  const handleNext = useCallback(async () => {
    if (!stepSlug) return;
    if (stepHandle.onAttemptNext) {
      const ok = await stepHandle.onAttemptNext();
      if (!ok) return;
    }
    const next = nextStepSlug(stepSlug);
    if (next) {
      // Mark the destination as reached BEFORE navigating, otherwise the
      // forward-navigation gate (see effect above) will bounce us back.
      const nextIndex = stepIndexBySlug(next);
      actions.markStepReached(nextIndex);
      navigate(`/file-a-complaint/${next}`);
    }
  }, [stepSlug, navigate, stepHandle, actions]);

  const handleExit = useCallback(() => {
    // Guest flow has no draft persistence, so "exit" really means discard.
    // Be honest about that in the confirm dialog.
    if (
      confirm(
        "Exit this complaint?\n\nYour progress will be discarded. " +
          "You can start a new complaint any time."
      )
    ) {
      actions.reset();
      navigate("/");
    }
  }, [actions, navigate]);

  // Unknown / missing slug -> bounce to step 1. Must come AFTER hooks above.
  if (!step) {
    return <Navigate to={`/file-a-complaint/${FIRST_STEP_SLUG}`} replace />;
  }

  // Step 1: no Previous, AND no button bar at all until guest has verified
  // (so the "Get Started" CTA in the page content is the only action).
  // Step 7: no button bar (confirmation page has its own actions).
  const isFirst = currentIndex === 0;
  const isConfirmation = step.slug === "confirmation";
  const isReview = step.slug === "review";
  const isVerified = !!state.verified_email;
  const showButtonBar = !isConfirmation && (!isFirst || isVerified);

  return (
    <main
      id="main-content"
      tabIndex={-1}
      className="ds-l-container ds-u-padding-y--5"
    >
      <div className="ds-u-margin-bottom--4">
        <StepIndicator currentIndex={currentIndex} />
      </div>

      <div className="ds-l-row">
        <div className="ds-l-col--12 ds-l-lg-col--10">
          <p className="ds-u-margin--0 ds-u-color--muted ds-u-font-size--sm">
            Step {currentIndex + 1} of {STEPS.length}
          </p>
          <h1 className="ds-u-margin-top--1 ds-u-margin-bottom--3">
            {step.title}
          </h1>

          <ErrorBoundary>
            <Outlet context={{ setStepHandle }} />
          </ErrorBoundary>

          {showButtonBar && (
            <ButtonBar
              onPrev={isFirst ? null : handlePrev}
              onNext={handleNext}
              onExit={handleExit}
              nextLabel={isReview ? "Submit Complaint" : "Next"}
              canGoNext={stepHandle.canGoNext}
            />
          )}
        </div>
      </div>
    </main>
  );
}

export default function WizardLayout() {
  return (
    <WizardProvider>
      <WizardLayoutInner />
    </WizardProvider>
  );
}
