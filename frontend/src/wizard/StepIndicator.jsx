import { STEPS } from "./stepConfig.js";
import "./StepIndicator.css";

// Custom step indicator. We deliberately don't use CMSDS <StepList> here --
// it's designed for save/resume workflows and bakes in a "Resume" badge plus
// other behavior that doesn't fit a single-session wizard. The markup below
// is plain semantic HTML using CMSDS color tokens via the .css file, so it
// still inherits the theme.

export default function StepIndicator({ currentIndex }) {
  return (
    <nav aria-label="Complaint filing progress" className="asett-stepper">
      <ol className="asett-stepper__list">
        {STEPS.map((step, i) => {
          const status =
            i < currentIndex
              ? "complete"
              : i === currentIndex
                ? "current"
                : "future";
          return (
            <li
              key={step.slug}
              className={`asett-stepper__item asett-stepper__item--${status}`}
              aria-current={status === "current" ? "step" : undefined}
            >
              <span className="asett-stepper__marker" aria-hidden="true">
                {status === "complete" ? (
                  <svg
                    viewBox="0 0 16 16"
                    width="14"
                    height="14"
                    focusable="false"
                  >
                    <path
                      d="M6.5 11.5L3 8l1-1 2.5 2.5L12 4l1 1z"
                      fill="currentColor"
                    />
                  </svg>
                ) : (
                  i + 1
                )}
              </span>
              <span className="asett-stepper__label">{step.title}</span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
