import { Navigate } from "react-router-dom";
import { getAccessToken } from "../auth.js";

// Wrap admin routes that require an authenticated reviewer. If no access
// token in sessionStorage, redirect to /admin (the login screen).
//
// Note: we don't validate the token against the backend on every render --
// that would be a request storm. If the token's expired or invalid, the
// admin API calls inside the wrapped screen will fail with 401 and we'll
// surface the error there.

export default function RequireReviewerAuth({ children }) {
  const token = getAccessToken();
  if (!token) {
    return <Navigate to="/admin" replace />;
  }
  return children;
}
