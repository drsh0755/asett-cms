import { useEffect, useMemo, useState } from "react";
import { useOutletContext, useNavigate } from "react-router-dom";
import { Alert, Button } from "@cmsgov/design-system";
import { useWizard } from "../WizardContext.jsx";
import { useLookups } from "../../hooks/useLookups.js";
import { api, ApiError } from "../../api.js";
import "./Step6Review.css";

// Review & Submit. Display every value the user entered, with Edit buttons
// that jump back to the relevant step. The Next button (labelled "Submit
// Complaint" by the WizardLayout for this step) triggers the actual POST
// via onAttemptNext.

export default function Step6Review() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const { data: lookups } = useLookups();
  const navigate = useNavigate();

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  // Build the submission payload from wizard state. Done in a memo so we
  // can both display values and submit the same shape consistently. We
  // depend on lookups to resolve state_code -> state_id (backend wants ID).
  const payload = useMemo(() => buildPayload(state, lookups), [state, lookups]);

  // Resolver helpers — turn IDs into human-readable names from lookups.
  const lookup = useMemo(() => buildLookupHelpers(lookups), [lookups]);

  // Register the submit handler with the layout. onAttemptNext is called
  // when the user clicks "Submit Complaint"; returning true advances to
  // Step 7. We set canGoNext=true here — by this point all earlier-step
  // validations have passed and the data is ready to send.
  useEffect(() => {
    setStepHandle({
      canGoNext: true,
      onAttemptNext: async () => {
        setSubmitError(null);
        setSubmitting(true);
        try {
          const res = await api.guest.submitComplaint(payload);
          actions.setSubmission(res);
          return true;
        } catch (err) {
          // FastAPI 422 puts a list of field errors in body.detail.
          // Surface them so we don't have to dig into devtools.
          let message =
            err instanceof ApiError
              ? err.message
              : "Submission failed. Please try again.";
          let details = null;
          if (err instanceof ApiError && Array.isArray(err.body?.detail)) {
            details = err.body.detail.map((d) => ({
              path: Array.isArray(d.loc) ? d.loc.join(".") : String(d.loc),
              msg: d.msg || d.type || "invalid",
            }));
            message = `Request failed: ${err.status} (${details.length} field issue${details.length === 1 ? "" : "s"})`;
          }
          setSubmitError({ message, details });
          return false;
        } finally {
          setSubmitting(false);
        }
      },
    });
  }, [setStepHandle, payload, actions]);

  const c = state.complainant;
  const f = state.filed_against_entity;
  const cmp = state.complaint;
  const attachments = state.staged_attachments;

  function jumpTo(slug) {
    navigate(`/file-a-complaint/${slug}`);
  }

  return (
    <div className="ds-l-row">
      <div className="ds-l-col--12">
        <p>
          Review the information below. Click <strong>Edit</strong> on any
          section to make changes before submitting.
        </p>

        {submitError && (
          <Alert variation="error" className="ds-u-margin-bottom--3">
            <h3 className="ds-c-alert__heading">Couldn&rsquo;t submit</h3>
            <p className="ds-c-alert__text">{submitError.message}</p>
            {submitError.details && submitError.details.length > 0 && (
              <ul className="ds-u-margin-top--1 ds-u-margin-bottom--0">
                {submitError.details.map((d, i) => (
                  <li key={i} className="ds-u-font-size--sm">
                    <code>{d.path}</code>: {d.msg}
                  </li>
                ))}
              </ul>
            )}
          </Alert>
        )}

        {submitting && (
          <p className="ds-u-color--muted ds-u-margin-bottom--3">
            Submitting your complaint&hellip;
          </p>
        )}

        {/* Complaint Type */}
        <ReviewSection
          title="Complaint Type"
          onEdit={() => jumpTo("type")}
        >
          <ReviewRow
            label="Selected Type"
            value={lookup.complaintTypeName(cmp.complaint_type_id)}
          />
        </ReviewSection>

        {/* Complaint Details */}
        <ReviewSection
          title="Complaint Details"
          onEdit={() => jumpTo("details")}
        >
          <ReviewRow
            label="Subject"
            value={lookup.complaintTypeName(cmp.complaint_type_id)}
          />
          <ReviewRow label="Complaint Description" value={cmp.description} />
          {cmp.actions_taken && (
            <ReviewRow label="Actions Taken" value={cmp.actions_taken} />
          )}
          <ReviewRow
            label="Incident Date"
            value={formatDate(cmp.incident_date)}
          />
          {cmp.transaction_type_id && (
            <ReviewRow
              label="Transaction Type"
              value={lookup.transactionTypeName(cmp.transaction_type_id)}
            />
          )}
          {cmp.previous_tracking_id && (
            <ReviewRow
              label="Previous Tracking ID"
              value={cmp.previous_tracking_id}
            />
          )}
          <ReviewRow
            label="Attachments"
            value={
              attachments.length === 0
                ? "None"
                : (
                    <ul className="asett-review__inline-list">
                      {attachments.map((a) => (
                        <li key={a.staged_attachment_id}>
                          {a.original_filename}
                          {a.attachment_type_id != null && (
                            <span className="ds-u-color--muted ds-u-font-size--sm">
                              {" "}
                              ({lookup.attachmentTypeName(a.attachment_type_id)})
                            </span>
                          )}
                        </li>
                      ))}
                    </ul>
                  )
            }
          />
        </ReviewSection>

        {/* Complainant */}
        <ReviewSection
          title="Complainant Information"
          onEdit={() => jumpTo("complainant")}
        >
          <ReviewRow
            label="Anonymous"
            value={c.is_anonymous ? "Yes" : "No"}
          />
          <ReviewRow
            label="Consent to Share Information"
            value={c.is_anonymous ? "No" : "Yes"}
          />
          <ReviewRow
            label="Name"
            value={joinName(lookup.titleName(c.title_id), c.first_name, c.middle_initial, c.last_name)}
          />
          <ReviewRow label="Email Address" value={c.email} />
          <ReviewRow label="Contact Number" value={c.contact_phone} />
          {c.cell_phone && <ReviewRow label="Alternate Contact Number" value={c.cell_phone} />}
          <ReviewRow
            label="Address"
            value={formatAddress(c.address, lookup.stateName)}
          />
          <ReviewRow label="Complainant Organization" value={c.org_name} />
          <ReviewRow
            label="Organization Type"
            value={
              lookup.orgTypeCode(c.org_type_id) === "OTHER" && c.org_type_other
                ? `Other — ${c.org_type_other}`
                : lookup.orgTypeName(c.org_type_id)
            }
          />
          {c.org_role && <ReviewRow label="Organization Role" value={c.org_role} />}
          {c.org_phone && <ReviewRow label="Organization Phone" value={c.org_phone} />}
        </ReviewSection>

        {/* FAE */}
        <ReviewSection
          title="FAE Information"
          onEdit={() => jumpTo("fae")}
        >
          <ReviewRow
            label="Name"
            value={joinName(lookup.titleName(f.title_id), f.first_name, f.middle_initial, f.last_name)}
          />
          <ReviewRow label="Contact Email Address" value={f.email} />
          <ReviewRow label="Contact Number" value={f.contact_phone} />
          {f.cell_phone && <ReviewRow label="Alternate Contact Number" value={f.cell_phone} />}
          <ReviewRow
            label="Address"
            value={formatAddress(f.address, lookup.stateName)}
          />
          <ReviewRow label="FAE Organization" value={f.org_name} />
          <ReviewRow
            label="Organization Type"
            value={
              lookup.orgTypeCode(f.org_type_id) === "OTHER" && f.org_type_other
                ? `Other — ${f.org_type_other}`
                : lookup.orgTypeName(f.org_type_id)
            }
          />
          {f.org_role && <ReviewRow label="Organization Role" value={f.org_role} />}
          {f.org_phone && <ReviewRow label="Organization Phone" value={f.org_phone} />}
        </ReviewSection>

        <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--3">
          By submitting, you certify that the information provided is true
          and accurate to the best of your knowledge.
        </p>
      </div>
    </div>
  );
}

// --- ReviewSection / ReviewRow ----------------------------------------------

function ReviewSection({ title, onEdit, children }) {
  return (
    <section className="asett-review__section">
      <div className="asett-review__section-header">
        <h2 className="ds-h3 ds-u-margin--0">{title}</h2>
        <Button variation="ghost" size="small" onClick={onEdit}>
          Edit
        </Button>
      </div>
      <dl className="asett-review__list">{children}</dl>
    </section>
  );
}

function ReviewRow({ label, value }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{isEmpty(value) ? <span className="ds-u-color--muted">—</span> : value}</dd>
    </>
  );
}

function isEmpty(v) {
  if (v == null) return true;
  if (typeof v === "string") return v.trim() === "";
  if (Array.isArray(v)) return v.length === 0;
  return false;
}

// --- Helpers ---------------------------------------------------------------

function formatDate(isoDate) {
  if (!isoDate) return null;
  // Date input value is "YYYY-MM-DD"; render as "Mon DD, YYYY".
  const d = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(d.getTime())) return isoDate;
  return d.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function joinName(title, first, mi, last) {
  const parts = [title, first, mi ? `${mi}.` : null, last].filter(Boolean);
  return parts.join(" ");
}

function formatAddress(addr, stateName) {
  if (!addr) return null;
  const line1 = addr.line_1;
  const line2 = addr.line_2;
  // US convention: "City, State ZIP" (state and zip joined by space, not comma)
  const cityPart = addr.city || "";
  const stateZip = [stateName(addr.state_code), addr.zip_code]
    .filter(Boolean)
    .join(" ");
  const cityStZip = [cityPart, stateZip].filter(Boolean).join(", ");
  if (!line1 && !cityStZip) return null;
  return (
    <>
      {line1 && <div>{line1}</div>}
      {line2 && <div>{line2}</div>}
      {cityStZip && <div>{cityStZip}</div>}
    </>
  );
}

function buildLookupHelpers(lookups) {
  const idMap = (arr, idField, labelField = "name") => {
    const m = new Map();
    (arr || []).forEach((row) => {
      if (row && row[idField] != null) m.set(row[idField], row[labelField]);
    });
    return (id) => (id != null ? m.get(id) || null : null);
  };
  const codeMap = (arr, idField, codeField = "code") => {
    const m = new Map();
    (arr || []).forEach((row) => {
      if (row && row[idField] != null) m.set(row[idField], row[codeField]);
    });
    return (id) => (id != null ? m.get(id) || null : null);
  };
  return {
    complaintTypeName: idMap(lookups?.complaint_types, "complaint_type_id"),
    transactionTypeName: idMap(
      lookups?.transaction_types,
      "transaction_type_id"
    ),
    attachmentTypeName: idMap(lookups?.attachment_types, "attachment_type_id"),
    orgTypeName: idMap(lookups?.organization_types, "org_type_id"),
    orgTypeCode: codeMap(lookups?.organization_types, "org_type_id"),
    titleName: idMap(lookups?.titles, "title_id"),
    stateName: (code) => {
      const row = (lookups?.states || []).find((s) => s.code === code);
      return row?.name || code || null;
    },
  };
}

// --- Payload assembly -------------------------------------------------------
//
// Translates our wizard state into the exact shape backend expects per
// ComplaintSubmitRequest (see backend/app/schemas/complaint_submit.py).
// Field renames are common -- our reducer uses friendly short names, backend
// uses the canonical ASETT field names.

function stateCodeToId(stateCode, lookups) {
  if (!stateCode) return null;
  const row = (lookups?.states || []).find((s) => s.code === stateCode);
  return row?.state_id ?? null;
}

function mapAddress(addr, lookups) {
  return {
    address_line_1: addr?.line_1 || "",
    address_line_2: addr?.line_2 || null,
    city: addr?.city || "",
    state_id: stateCodeToId(addr?.state_code, lookups),
    zip_code: addr?.zip_code || "",
  };
}

function buildPayload(state, lookups) {
  const c = state.complainant;
  const f = state.filed_against_entity;
  const cmp = state.complaint;

  // Complainant: our reducer uses short field names; backend wants the long
  // ASETT versions. is_anonymous is UI-only -- its inverse becomes the
  // consent_to_share_info flag on the complaint section.
  const complainant = {
    title_id: c.title_id || null,
    first_name: c.first_name || "",
    middle_initial: c.middle_initial || null,
    last_name: c.last_name || "",
    organization_name: c.org_name || "",
    org_type_id: c.org_type_id,
    org_type_other: c.org_type_other || null,
    organization_role: c.org_role || null,
    organization_phone: c.org_phone || "",
    address: mapAddress(c.address, lookups),
    email: c.email,
    contact_phone: c.contact_phone || "",
    cell_phone: c.cell_phone || null,
  };

  const filed_against_entity = {
    fae_organization_name: f.org_name || "",
    org_type_id: f.org_type_id || null,
    organization_role: f.org_role || null,
    title_id: f.title_id || null,
    first_name: f.first_name || "",
    middle_initial: f.middle_initial || null,
    last_name: f.last_name || "",
    address: mapAddress(f.address, lookups),
    contact_email: f.email,
    phone_number: f.contact_phone || "",
    cell_phone: f.cell_phone || null,
  };

  const complaint = {
    complaint_type_id: cmp.complaint_type_id,
    transaction_type_id: cmp.transaction_type_id,
    complaint_description: cmp.description || "",
    incident_occurred_date: cmp.incident_date || null,
    previous_complaint_tracking_id: cmp.previous_tracking_id || null,
    actions_taken_to_resolve: cmp.actions_taken || null,
    consent_to_share_info: !c.is_anonymous,
  };

  return {
    complainant,
    filed_against_entity,
    complaint,
    staged_attachment_ids: state.staged_attachments.map(
      (a) => a.staged_attachment_id
    ),
  };
}
