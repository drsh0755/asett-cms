import { useNavigate } from "react-router-dom";
import { clearAccessToken } from "../auth.js";

// Thin bar shown above admin pages with the current sign-in state and a
// sign-out link. Doesn't replace SiteChrome -- it sits inside the main
// content area at the top of the admin layout.
//
// We don't decode the JWT to show the user's email; instead, the admin
// pages pass whatever they want shown via the `userLabel` prop. For now
// we hardcode "Reviewer" because we don't have a /me endpoint.

export default function AdminChrome({ userLabel = "Reviewer" }) {
  const navigate = useNavigate();

  function handleSignOut() {
    clearAccessToken();
    navigate("/admin", { replace: true });
  }

  return (
    <div className="ds-u-fill--gray-lightest ds-u-border-bottom--1 ds-u-padding-y--1">
      <div className="ds-l-container ds-u-display--flex ds-u-justify-content--between ds-u-align-items--center">
        <span className="ds-u-font-size--sm ds-u-color--muted">
          Signed in as <strong>{userLabel}</strong>
        </span>
        <button
          type="button"
          onClick={handleSignOut}
          className="ds-u-color--primary ds-u-font-size--sm"
          style={{
            background: "none",
            border: "none",
            cursor: "pointer",
            padding: 0,
            textDecoration: "underline",
          }}
        >
          Sign out
        </button>
      </div>
    </div>
  );
}
