import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button, TextField, Alert } from "@cmsgov/design-system";
import { api, ApiError } from "../api.js";
import { getAccessToken } from "../auth.js";
import MfaModal from "./MfaModal.jsx";

// Reviewer login. Step 1: email + password -> POST /auth/login returns a
// challenge_id. Step 2: open MfaModal which handles the code verification.
//
// If the user is already authenticated (access token in storage), bounce
// them to /admin/complaints on mount.

export default function AdminLogin() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [mfa, setMfa] = useState(null); // { challengeId, email } when open

  useEffect(() => {
    if (getAccessToken()) {
      navigate("/admin/complaints", { replace: true });
    }
  }, [navigate]);

  async function handleLogin(e) {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.auth.login(email.trim(), password);
      setMfa({ challengeId: res.challenge_id, email: email.trim() });
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Sign-in failed. Please try again.";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  }

  function handleMfaVerified() {
    setMfa(null);
    navigate("/admin/complaints", { replace: true });
  }

  return (
    <main
      id="main-content"
      tabIndex={-1}
      className="ds-l-container ds-u-padding-y--6"
    >
      <div className="ds-l-row">
        <div className="ds-l-col--12 ds-l-md-col--6 ds-l-lg-col--5">
          <h1 className="ds-u-margin-top--0">Reviewer Sign In</h1>
          <p className="ds-text--lead">
            Sign in to review and process complaints assigned to you.
          </p>

          {error && (
            <Alert variation="error" className="ds-u-margin-bottom--3">
              <p className="ds-c-alert__text">{error}</p>
            </Alert>
          )}

          <form onSubmit={handleLogin}>
            <TextField
              name="email"
              label="Email address"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              required
            />
            <TextField
              name="password"
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className="ds-u-margin-top--3"
              required
            />
            <div className="ds-u-margin-top--4">
              <Button
                type="submit"
                variation="solid"
                disabled={submitting || !email.trim() || !password}
              >
                {submitting ? "Signing in\u2026" : "Sign in"}
              </Button>
            </div>
          </form>

          <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--4">
            After password verification, we&rsquo;ll send a one-time code to
            your email to complete sign-in.
          </p>
        </div>
      </div>

      <MfaModal
        isOpen={!!mfa}
        challengeId={mfa?.challengeId}
        email={mfa?.email}
        onClose={() => setMfa(null)}
        onVerified={handleMfaVerified}
      />
    </main>
  );
}
