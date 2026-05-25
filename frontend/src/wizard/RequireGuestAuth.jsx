import { Navigate } from "react-router-dom";
import { getGuestToken } from "../auth.js";
import { useWizard } from "./WizardContext.jsx";

// Wraps any wizard step that requires guest authentication. If the user has
// no guest token in sessionStorage (or no verified email in wizard state),
// bounce them back to Step 1 to verify.
//
// Use case: someone types /file-a-complaint/complainant directly, or their
// session expired after a long pause. Either way, they can't proceed.

export default function RequireGuestAuth({ children }) {
  const { state } = useWizard();
  const hasToken = !!getGuestToken();
  const hasEmail = !!state.verified_email;

  if (!hasToken || !hasEmail) {
    return <Navigate to="/file-a-complaint/start" replace />;
  }
  return children;
}
