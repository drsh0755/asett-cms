import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { Alert, Button } from "@cmsgov/design-system";
import { api, ApiError } from "../api.js";
import { clearAccessToken, getAccessToken } from "../auth.js";
import AdminChrome from "./AdminChrome.jsx";
import StatusBadge from "./StatusBadge.jsx";
import ActionModal from "./ActionModal.jsx";
import "./AdminComplaintDetail.css";

// Reviewer complaint detail. Read-only view of all submitted data + status
// history, plus an action panel for Approve / Deny / Needs More Info.
// Actions are only enabled when current status is RECEIVED (per backend
// constraint).

export default function AdminComplaintDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [actionOpen, setActionOpen] = useState(null); // "approve" | "deny" | "needs_more_info"
  const [actionSubmitting, setActionSubmitting] = useState(false);
  const [actionError, setActionError] = useState(null);

  // Per-attachment download state, keyed by the attachment's id. Used to
  // disable a single Download button while its fetch is in flight without
  // blocking the others.
  const [downloading, setDownloading] = useState({});

  const fetchDetail = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.admin.getComplaint(id);
      setData(res);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAccessToken();
        navigate("/admin", { replace: true });
        return;
      }
      setError(
        err instanceof ApiError
          ? err.message
          : "Couldn't load complaint. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [id, navigate]);

  useEffect(() => {
    fetchDetail();
  }, [fetchDetail]);

  async function handleAction(action, notes) {
    setActionSubmitting(true);
    setActionError(null);
    try {
      await api.admin.action(id, action, notes || null);
      setActionOpen(null);
      // Refresh the detail to show the new status + history entry
      fetchDetail();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAccessToken();
        navigate("/admin", { replace: true });
        return;
      }
      setActionError(
        err instanceof ApiError
          ? err.message
          : "Action failed. Please try again."
      );
    } finally {
      setActionSubmitting(false);
    }
  }

  async function handleDownloadAttachment(att) {
    // Backend column is complaint_attachment_id, but the serializer may
    // alias it as attachment_id. Try both.
    const attId = att.complaint_attachment_id ?? att.attachment_id;
    if (!attId) {
      alert("Attachment is missing an id; cannot download.");
      return;
    }

    const token = getAccessToken();
    if (!token) {
      clearAccessToken();
      navigate("/admin", { replace: true });
      return;
    }

    setDownloading((m) => ({ ...m, [attId]: true }));

    try {
      const res = await fetch(
        `/api/v1/admin/attachments/${attId}/download`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (res.status === 401) {
        clearAccessToken();
        navigate("/admin", { replace: true });
        return;
      }

      if (!res.ok) {
        const text = await res.text().catch(() => "");
        alert(
          `Download failed (${res.status})` + (text ? `: ${text}` : "")
        );
        return;
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = att.original_filename || `attachment-${attId}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert("Download failed. Please try again.");
    } finally {
      setDownloading((m) => {
        const next = { ...m };
        delete next[attId];
        return next;
      });
    }
  }

  const canTakeAction = data?.status_code === "RECEIVED";

  return (
    <>
      <AdminChrome />
      <main
        id="main-content"
        tabIndex={-1}
        className="ds-l-container ds-u-padding-y--5"
      >
        <p className="ds-u-margin-top--0 ds-u-margin-bottom--2">
          <Link to="/admin/complaints" className="ds-u-color--primary">
            &larr; Back to complaints
          </Link>
        </p>

        {loading && <p className="ds-u-color--muted">Loading&hellip;</p>}

        {error && (
          <Alert variation="error" className="ds-u-margin-bottom--3">
            <p className="ds-c-alert__text">{error}</p>
            <Button
              variation="solid"
              size="small"
              onClick={fetchDetail}
              className="ds-u-margin-top--2"
            >
              Try again
            </Button>
          </Alert>
        )}

        {data && (
          <>
            {/* Header strip with tracking ID + status */}
            <div className="asett-detail-header">
              <div>
                <p className="ds-u-margin--0 ds-u-color--muted ds-u-font-size--sm">
                  Complaint
                </p>
                <h1 className="ds-u-margin-top--1 ds-u-margin-bottom--0">
                  {data.tracking_id || `#${data.complaint_id}`}
                </h1>
              </div>
              <StatusBadge
                code={data.status_code}
                name={data.status_name}
              />
            </div>

            {/* Action panel */}
            <div className="asett-action-panel">
              {canTakeAction ? (
                <>
                  <p className="ds-u-margin-top--0">
                    <strong>Take action on this complaint</strong>
                  </p>
                  <div className="asett-action-panel__buttons">
                    <Button
                      variation="solid"
                      onClick={() => setActionOpen("approve")}
                    >
                      Approve for Intake
                    </Button>
                    <Button onClick={() => setActionOpen("needs_more_info")}>
                      Needs More Info
                    </Button>
                    <Button
                      variation="danger"
                      onClick={() => setActionOpen("deny")}
                    >
                      Deny for Intake
                    </Button>
                  </div>
                </>
              ) : (
                <p className="ds-u-margin--0 ds-u-color--muted">
                  Actions are only available while the complaint status is{" "}
                  <em>Received</em>. Current status: {data.status_name}.
                </p>
              )}
            </div>

            {/* Detail sections */}
            <Section title="Complaint Details">
              <Row label="Type" value={data.complaint_type_name} />
              {data.transaction_type_name && (
                <Row label="Transaction" value={data.transaction_type_name} />
              )}
              <Row label="Description" value={data.complaint_description} />
              {data.actions_taken_to_resolve && (
                <Row
                  label="Actions Taken"
                  value={data.actions_taken_to_resolve}
                />
              )}
              <Row
                label="Incident Date"
                value={formatDate(data.incident_occurred_date)}
              />
              {data.previous_complaint_tracking_id && (
                <Row
                  label="Previous Tracking ID"
                  value={data.previous_complaint_tracking_id}
                />
              )}
              <Row
                label="Submitted"
                value={formatDateTime(data.submission_date || data.created_at)}
              />
              <Row
                label="Guest submission"
                value={data.is_guest_submission ? "Yes" : "No"}
              />
              {data.guest_email && (
                <Row label="Guest email" value={data.guest_email} />
              )}
              <Row
                label="Consent to share info"
                value={data.consent_to_share_info ? "Yes" : "No"}
              />
            </Section>

            <Section title="Complainant">
              <PersonOrgBlock
                data={data.complainant}
                orgKey="organization_name"
                phoneKey="contact_phone"
                emailKey="email"
              />
            </Section>

            <Section title="Filed Against Entity">
              <PersonOrgBlock
                data={data.filed_against_entity}
                orgKey="fae_organization_name"
                phoneKey="phone_number"
                emailKey="contact_email"
              />
            </Section>

            <Section title="Attachments">
              {(data.attachments || []).length === 0 ? (
                <p className="ds-u-color--muted ds-u-margin--0">
                  No attachments.
                </p>
              ) : (
                <ul className="asett-attach-summary">
                  {data.attachments.map((a) => {
                    const attId =
                      a.complaint_attachment_id ?? a.attachment_id;
                    const isDownloading = !!downloading[attId];
                    return (
                      <li
                        key={attId}
                        className="asett-attach-summary__row"
                      >
                        <div className="asett-attach-summary__info">
                          <strong>{a.original_filename}</strong>
                          <span className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-left--1">
                            ({formatBytes(a.file_size_bytes)} —{" "}
                            {a.attachment_type_name || "Untyped"})
                          </span>
                        </div>
                        <Button
                          type="button"
                          size="small"
                          variation="ghost"
                          disabled={isDownloading}
                          onClick={() => handleDownloadAttachment(a)}
                        >
                          {isDownloading ? "Downloading\u2026" : "Download"}
                        </Button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </Section>

            <Section title="Status History">
              {(data.status_history || []).length === 0 ? (
                <p className="ds-u-color--muted ds-u-margin--0">
                  No status changes recorded yet.
                </p>
              ) : (
                <ol className="asett-history-list">
                  {data.status_history.map((h) => (
                    <li key={h.history_id}>
                      <div>
                        <strong>{h.to_status_code}</strong>
                        {h.from_status_code && (
                          <span className="ds-u-color--muted ds-u-font-size--sm">
                            {" "}
                            ← {h.from_status_code}
                          </span>
                        )}
                      </div>
                      <div className="ds-u-color--muted ds-u-font-size--sm">
                        {formatDateTime(h.changed_at)}
                        {h.changed_by_email && ` · ${h.changed_by_email}`}
                      </div>
                      {h.notes && (
                        <div className="asett-history-list__notes">
                          {h.notes}
                        </div>
                      )}
                    </li>
                  ))}
                </ol>
              )}
            </Section>
          </>
        )}
      </main>

      <ActionModal
        isOpen={!!actionOpen}
        action={actionOpen}
        trackingId={data?.tracking_id || `#${data?.complaint_id || ""}`}
        onClose={() => {
          if (!actionSubmitting) {
            setActionOpen(null);
            setActionError(null);
          }
        }}
        onConfirm={handleAction}
        submitting={actionSubmitting}
        error={actionError}
      />
    </>
  );
}

// --- Small layout helpers ---------------------------------------------------

function Section({ title, children }) {
  return (
    <section className="asett-detail-section">
      <h2 className="ds-h3 ds-u-margin-top--0 ds-u-margin-bottom--2">{title}</h2>
      {children}
    </section>
  );
}

function Row({ label, value }) {
  return (
    <div className="asett-detail-row">
      <span className="asett-detail-row__label">{label}</span>
      <span className="asett-detail-row__value">
        {isEmpty(value) ? <span className="ds-u-color--muted">—</span> : value}
      </span>
    </div>
  );
}

function PersonOrgBlock({ data, orgKey, phoneKey, emailKey }) {
  if (!data) {
    return (
      <p className="ds-u-color--muted ds-u-margin--0">No information.</p>
    );
  }
  const fullName = [
    data.title_name,
    data.first_name,
    data.middle_initial ? `${data.middle_initial}.` : null,
    data.last_name,
  ]
    .filter(Boolean)
    .join(" ");
  const addr = data.address;
  return (
    <>
      <Row label="Name" value={fullName} />
      <Row label="Email" value={data[emailKey]} />
      <Row label="Contact Phone Number" value={data[phoneKey]} />
      {data.cell_phone && (
        <Row label="Alternate Contact Phone Number" value={data.cell_phone} />
      )}
      {addr && (
        <Row
          label="Address"
          value={
            <>
              {addr.address_line_1 && <div>{addr.address_line_1}</div>}
              {addr.address_line_2 && <div>{addr.address_line_2}</div>}
              <div>
                {[addr.city, addr.state_name || addr.state_code, addr.zip_code]
                  .filter(Boolean)
                  .join(", ")}
              </div>
            </>
          }
        />
      )}
      <Row label="Organization" value={data[orgKey]} />
      <Row
        label="Organization Type"
        value={
          data.org_type_code === "OTHER" && data.org_type_other
            ? `Other — ${data.org_type_other}`
            : data.org_type_name
        }
      />
      {data.organization_role && (
        <Row label="Organization Role" value={data.organization_role} />
      )}
      {data.organization_phone && (
        <Row label="Organization Phone" value={data.organization_phone} />
      )}
    </>
  );
}

// --- Formatters -------------------------------------------------------------

function isEmpty(v) {
  if (v == null) return true;
  if (typeof v === "string") return v.trim() === "";
  return false;
}

function formatDate(iso) {
  if (!iso) return null;
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function formatDateTime(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function formatBytes(n) {
  if (!n) return "0 B";
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}