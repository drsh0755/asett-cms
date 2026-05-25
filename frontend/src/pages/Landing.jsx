import { Button } from "@cmsgov/design-system";
import { useNavigate } from "react-router-dom";

export default function Landing() {
  const navigate = useNavigate();

  return (
    <main
      id="main-content"
      tabIndex={-1}
      className="ds-l-container ds-u-padding-y--6"
    >
      <div className="ds-l-row">
        <div className="ds-l-col--12 ds-l-md-col--10 ds-l-lg-col--8">
          <p className="ds-u-margin--0 ds-u-color--primary ds-u-font-weight--semibold">
            ASETT
          </p>
          <h1 className="ds-u-margin-top--1 ds-u-margin-bottom--2">
            Administrative Simplification Enforcement and Testing Tool
          </h1>
          <p className="ds-text--lead ds-u-margin-bottom--4">
            File a complaint about HIPAA administrative simplification
            violations, or sign in to review complaints assigned to you.
          </p>
        </div>
      </div>

      <div className="ds-l-row ds-u-margin-top--2">
        <div className="ds-l-col--12 ds-l-md-col--6 ds-u-margin-bottom--3">
          <div className="ds-c-card ds-u-padding--3">
            <h2 className="ds-h3 ds-u-margin-top--0">File a complaint</h2>
            <p>
              Submit a complaint about a non-compliant transaction, code set,
              unique identifier, or operating rule. No account required &mdash;
              we&rsquo;ll verify your email before you begin.
            </p>
            <Button
              variation="solid"
              onClick={() => navigate("/file-a-complaint")}
            >
              Get started
            </Button>
          </div>
        </div>

        <div className="ds-l-col--12 ds-l-md-col--6 ds-u-margin-bottom--3">
          <div className="ds-c-card ds-u-padding--3">
            <h2 className="ds-h3 ds-u-margin-top--0">Reviewer sign in</h2>
            <p>
              CMS reviewers can sign in to view the complaint queue, examine
              submissions, and approve, deny, or request more information.
            </p>
            <Button onClick={() => navigate("/admin")}>Sign in</Button>
          </div>
        </div>
      </div>
    </main>
  );
}
