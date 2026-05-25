import { Button } from "@cmsgov/design-system";

// Reusable bottom button row. Each step decides whether Next is allowed by
// passing canGoNext from its own validation.
//
// Props:
//   onPrev, onNext, onExit -- callbacks (any may be null to hide that button)
//   nextLabel -- defaults to "Next"; Step 6 uses "Submit", Step 7 uses "Done"
//   canGoNext -- disables Next button when false
//   isSubmitting -- shows loading state on Next (for the submit step)

export default function ButtonBar({
  onPrev,
  onNext,
  onExit,
  nextLabel = "Next",
  canGoNext = true,
  isSubmitting = false,
}) {
  return (
    <div className="ds-u-margin-top--5 ds-u-padding-top--3 ds-u-border-top--1 ds-u-display--flex ds-u-justify-content--between ds-u-align-items--center ds-u-flex-wrap--wrap">
      <div>
        {onPrev && (
          <Button onClick={onPrev} variation="ghost">
            &larr; Previous
          </Button>
        )}
      </div>
      <div className="ds-u-display--flex" style={{ gap: "0.5rem" }}>
        {onExit && (
          <Button onClick={onExit} variation="ghost">
            Exit
          </Button>
        )}
        {onNext && (
          <Button
            onClick={onNext}
            variation="solid"
            disabled={!canGoNext || isSubmitting}
          >
            {isSubmitting ? "Submitting\u2026" : nextLabel}
          </Button>
        )}
      </div>
    </div>
  );
}