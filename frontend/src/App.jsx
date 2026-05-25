import { Routes, Route, Navigate } from "react-router-dom";

import Landing from "./pages/Landing.jsx";
import SiteChrome from "./components/SiteChrome.jsx";

import WizardLayout from "./wizard/WizardLayout.jsx";
import RequireGuestAuth from "./wizard/RequireGuestAuth.jsx";
import Step1Start from "./wizard/steps/Step1Start.jsx";
import Step2Type from "./wizard/steps/Step2Type.jsx";
import Step3Details from "./wizard/steps/Step3Details.jsx";
import Step4Complainant from "./wizard/steps/Step4Complainant.jsx";
import Step5Fae from "./wizard/steps/Step5Fae.jsx";
import Step6Review from "./wizard/steps/Step6Review.jsx";
import Step7Confirmation from "./wizard/steps/Step7Confirmation.jsx";

import AdminLogin from "./admin/AdminLogin.jsx";
import AdminComplaints from "./admin/AdminComplaints.jsx";
import AdminComplaintDetail from "./admin/AdminComplaintDetail.jsx";
import RequireReviewerAuth from "./admin/RequireReviewerAuth.jsx";

const Guarded = ({ children }) => <RequireGuestAuth>{children}</RequireGuestAuth>;
const ReviewerGate = ({ children }) => (
  <RequireReviewerAuth>{children}</RequireReviewerAuth>
);

export default function App() {
  return (
    <SiteChrome>
      <Routes>
        <Route path="/" element={<Landing />} />

        {/* Guest wizard */}
        <Route path="/file-a-complaint" element={<WizardLayout />}>
          <Route index element={<Navigate to="start" replace />} />
          <Route path="start" element={<Step1Start />} />
          <Route path="type" element={<Guarded><Step2Type /></Guarded>} />
          <Route path="details" element={<Guarded><Step3Details /></Guarded>} />
          <Route path="complainant" element={<Guarded><Step4Complainant /></Guarded>} />
          <Route path="fae" element={<Guarded><Step5Fae /></Guarded>} />
          <Route path="review" element={<Guarded><Step6Review /></Guarded>} />
          <Route path="confirmation" element={<Guarded><Step7Confirmation /></Guarded>} />
          <Route path="*" element={<Navigate to="start" replace />} />
        </Route>

        {/* Reviewer / admin */}
        <Route path="/admin" element={<AdminLogin />} />
        <Route
          path="/admin/complaints"
          element={
            <ReviewerGate>
              <AdminComplaints />
            </ReviewerGate>
          }
        />
        <Route
          path="/admin/complaints/:id"
          element={
            <ReviewerGate>
              <AdminComplaintDetail />
            </ReviewerGate>
          }
        />

        <Route
          path="*"
          element={
            <main id="main-content" className="ds-l-container ds-u-padding-y--6">
              <h1>Page not found</h1>
              <p>The page you&rsquo;re looking for doesn&rsquo;t exist.</p>
            </main>
          }
        />
      </Routes>
    </SiteChrome>
  );
}
