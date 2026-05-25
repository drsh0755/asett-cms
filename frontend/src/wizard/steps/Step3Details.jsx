import { useEffect, useMemo, useState } from "react";
import { useOutletContext } from "react-router-dom";
import {
  TextField,
  Dropdown,
  Alert,
  Button,
} from "@cmsgov/design-system";
import { useLookups } from "../../hooks/useLookups.js";
import { useWizard } from "../WizardContext.jsx";
import { api, ApiError } from "../../api.js";
import "./Step3Details.css";

// ---- constants ----
const MIN_DESCRIPTION_CHARS = 20;
const MAX_FILE_BYTES = 25 * 1024 * 1024; // 25 MB; backend per-type max, used as fallback
const MAX_PAST_YEARS = 10;

// Tracking-id format: CM-YY-NNNNN (5 digits). Liberal regex; backend validates.
const PREV_TRACKING_RE = /^CM-\d{2}-\d{5}$/i;

// Red-asterisk required marker — matches the shared field components.
const req = (label) => (
  <>
    {label}{" "}
    <span aria-hidden="true" style={{ color: "#cd2026" }}>
      *
    </span>
  </>
);

export default function Step3Details() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const { data: lookups, loading: lookupsLoading, error: lookupsError } = useLookups();

  // --- local form state ---
  // We mirror the wizard state into local state for snappy typing, and write
  // back to the wizard context on blur or change. Simpler than fighting
  // re-renders by reading directly from context for every keystroke.

  const [description, setDescription] = useState(state.complaint.description || "");
  const [actionsTaken, setActionsTaken] = useState(
    state.complaint.actions_taken || ""
  );
  const [incidentDate, setIncidentDate] = useState(state.complaint.incident_date || ""); // "YYYY-MM-DD"
  const [prevTrackingId, setPrevTrackingId] = useState(
    state.complaint.previous_tracking_id || ""
  );
  const [transactionTypeId, setTransactionTypeId] = useState(
    state.complaint.transaction_type_id || ""
  );

  // --- attachment local state ---
  // For each row: { tempId, status, file?, attachment_type_id?, error?, staged? }
  // staged is the API response object once upload completes.
  const [rows, setRows] = useState(() =>
    // seed rows from wizard state on re-entry
    state.staged_attachments.map((a) => ({
      tempId: `existing-${a.staged_attachment_id}`,
      status: "uploaded",
      staged: a,
      attachment_type_id: a.attachment_type_id ?? null,
    }))
  );

  // --- derived ---
  const complaintTypeId = state.complaint.complaint_type_id;

  // Filter transaction types by complaint type when the lookup row has a
  // foreign-key field. Different deployments name this slightly differently;
  // be defensive about what exists on the row.
  const filteredTransactionTypes = useMemo(() => {
    if (!lookups) return [];
    const all = lookups.transaction_types || [];
    if (!complaintTypeId) return all;
    return all.filter((tt) => {
      // If the row exposes a complaint_type_id, filter on it. Otherwise,
      // assume the row applies to all complaint types.
      if (tt.complaint_type_id != null) {
        return tt.complaint_type_id === complaintTypeId;
      }
      return true;
    });
  }, [lookups, complaintTypeId]);

  const transactionTypeRequired = filteredTransactionTypes.length > 0;

  // Normalize allowed_file_types into a flat string[] of bare extensions
  // (no leading dot, lowercase). The /lookups response shape may give us
  // strings ["pdf","docx"] OR objects [{extension:"pdf",...}], so be
  // defensive about both.
  const allowedExts = useMemo(() => {
    const raw = lookups?.allowed_file_types || [];
    return raw
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          return item.extension || item.code || item.name || "";
        }
        return "";
      })
      .filter(Boolean)
      .map((s) => String(s).replace(/^\./, "").toLowerCase());
  }, [lookups]);

  // Allowed file extensions for the file <input accept="..."> attribute.
  const acceptAttr = useMemo(() => {
    if (!allowedExts.length) return undefined;
    return allowedExts.map((ext) => `.${ext}`).join(",");
  }, [allowedExts]);

  // Attachment-type options for the dropdown shown in each row.
  // Be defensive about field names: id could be attachment_type_id / id / code;
  // label could be name / display_name / description.
  const attachmentTypeOptions = useMemo(() => {
    const raw = lookups?.attachment_types || [];
    return raw
      .map((at) => {
        if (!at || typeof at !== "object") return null;
        const id = at.attachment_type_id ?? at.id ?? at.code ?? null;
        const label = at.name ?? at.display_name ?? at.description ?? "";
        if (id == null || !label) return null;
        return { label: String(label), value: String(id) };
      })
      .filter(Boolean);
  }, [lookups]);

  // Map extension -> max size in bytes, so a per-file size check uses the
  // backend's actual limit for that file type instead of a hardcoded cap.
  const maxSizeByExt = useMemo(() => {
    const raw = lookups?.allowed_file_types || [];
    const map = new Map();
    raw.forEach((item) => {
      if (!item || typeof item !== "object") return;
      const ext = String(item.extension || "").replace(/^\./, "").toLowerCase();
      const mb = Number(item.max_size_mb) || 25;
      if (ext) map.set(ext, mb * 1024 * 1024);
    });
    return map;
  }, [lookups]);

  // --- validation ---
  const today = useMemo(() => {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  }, []);

  function validateIncidentDate(value) {
    if (!value) return null; // empty -> no validation error displayed; required check happens elsewhere
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (!m) return "Enter a valid date.";
    const d = new Date(`${value}T00:00:00`);
    if (Number.isNaN(d.getTime())) return "Enter a valid date.";
    if (d > today) return "Incident date can't be in the future.";
    const earliest = new Date(today);
    earliest.setFullYear(today.getFullYear() - MAX_PAST_YEARS);
    if (d < earliest) {
      return `Incident date must be within the last ${MAX_PAST_YEARS} years.`;
    }
    return null;
  }

  function validateTrackingId(value) {
    if (!value) return null; // optional
    if (!PREV_TRACKING_RE.test(value.trim())) {
      return "Format must be CM-YY-NNNNN (e.g. CM-26-00123).";
    }
    return null;
  }

  const incidentDateError = validateIncidentDate(incidentDate);
  const trackingIdError = validateTrackingId(prevTrackingId);
  const descriptionError =
    description.length > 0 && description.length < MIN_DESCRIPTION_CHARS
      ? `Add at least ${MIN_DESCRIPTION_CHARS} characters (currently ${description.length}).`
      : null;

  const anyUploading = rows.some((r) => r.status === "uploading");
  // Rows that have been added but aren't usable yet (no type, or type but
  // no file). Also block on error rows so the user removes them before
  // proceeding -- prevents accidentally submitting with a broken row.
  const anyIncomplete = rows.some(
    (r) => r.status === "init" || r.status === "has_type" || r.status === "error"
  );

  const canGoNext =
    description.trim().length >= MIN_DESCRIPTION_CHARS &&
    !descriptionError &&
    !!incidentDate &&
    !incidentDateError &&
    !trackingIdError &&
    (!transactionTypeRequired || !!transactionTypeId) &&
    !anyUploading &&
    !anyIncomplete;

  // --- effects: sync to wizard state ---

  // Description / date / prev-tracking / transaction-type all flow to wizard
  // state on change. Debouncing isn't necessary -- the writes are cheap.
  useEffect(() => {
    actions.patchComplaint({ description });
    // intentionally exclude actions from deps; it's stable from useMemo upstream
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [description]);

  useEffect(() => {
    actions.patchComplaint({ actions_taken: actionsTaken });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [actionsTaken]);

  useEffect(() => {
    actions.patchComplaint({ incident_date: incidentDate });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [incidentDate]);

  useEffect(() => {
    actions.patchComplaint({ previous_tracking_id: prevTrackingId.trim() });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prevTrackingId]);

  useEffect(() => {
    actions.patchComplaint({
      transaction_type_id: transactionTypeId ? Number(transactionTypeId) : null,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transactionTypeId]);

  // Step gate
  useEffect(() => {
    setStepHandle({ canGoNext, onAttemptNext: null });
  }, [setStepHandle, canGoNext]);

  // --- attachment handlers -----------------------------------------------
  //
  // State machine per row:
  //   init       -> just added, no type, no file. Type dropdown is enabled,
  //                 "Choose file" button is disabled.
  //   has_type   -> type picked. "Choose file" enabled.
  //   uploading  -> file picked, POST in flight. Both controls disabled.
  //   uploaded   -> success. Type locked. Only Remove enabled.
  //   error      -> upload or validation failed. Show message + Remove.
  //
  // Drag-drop is intentionally removed. The complaint workflow benefits from
  // a deliberate per-file classification step; drag-drop encourages
  // skipping the type pick.

  function handleAddRow() {
    setRows((rs) => [
      ...rs,
      {
        tempId: `tmp-${crypto.randomUUID()}`,
        status: "init",
        attachment_type_id: null,
        file: null,
        staged: null,
        error: null,
      },
    ]);
  }

  function handleRowPickType(tempId, value) {
    const id = value ? Number(value) : null;
    setRows((rs) =>
      rs.map((r) =>
        r.tempId === tempId
          ? {
              ...r,
              attachment_type_id: id,
              status: id ? "has_type" : "init",
            }
          : r
      )
    );
  }

  function handleRowPickFile(tempId, file) {
    // Pre-flight validation.
    const ext = file.name.split(".").pop()?.toLowerCase();

    if (allowedExts.length && (!ext || !allowedExts.includes(ext))) {
      setRows((rs) =>
        rs.map((r) =>
          r.tempId === tempId
            ? {
                ...r,
                status: "error",
                file,
                error: `File type .${ext || "?"} isn't allowed.`,
              }
            : r
        )
      );
      return;
    }

    const maxBytes = maxSizeByExt.get(ext) || MAX_FILE_BYTES;
    if (file.size > maxBytes) {
      const mb = Math.round(maxBytes / 1024 / 1024);
      setRows((rs) =>
        rs.map((r) =>
          r.tempId === tempId
            ? {
                ...r,
                status: "error",
                file,
                error: `File is larger than ${mb} MB.`,
              }
            : r
        )
      );
      return;
    }

    // Mark as uploading and fire.
    let rowSnapshot;
    setRows((rs) =>
      rs.map((r) => {
        if (r.tempId === tempId) {
          rowSnapshot = { ...r, file, status: "uploading", error: null };
          return rowSnapshot;
        }
        return r;
      })
    );
    if (rowSnapshot) uploadRow(rowSnapshot);
  }

  async function uploadRow(row) {
    try {
      const res = await api.guest.uploadAttachment(
        row.file,
        row.attachment_type_id
      );
      setRows((rs) =>
        rs.map((r) =>
          r.tempId === row.tempId
            ? { ...r, status: "uploaded", staged: res, error: null }
            : r
        )
      );
      // Store in wizard state with the type bundled in (it's not on the
      // backend response but we know it from the upload request).
      actions.addAttachment({
        ...res,
        attachment_type_id: row.attachment_type_id,
      });
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Upload failed. Please try again.";
      setRows((rs) =>
        rs.map((r) =>
          r.tempId === row.tempId
            ? { ...r, status: "error", error: message }
            : r
        )
      );
    }
  }

  function handleRemoveRow(tempId) {
    setRows((rs) => {
      const target = rs.find((r) => r.tempId === tempId);
      if (target?.staged) {
        actions.removeAttachment(target.staged.staged_attachment_id);
      }
      return rs.filter((r) => r.tempId !== tempId);
    });
  }

  // --- render guards ---
  if (lookupsLoading) {
    return <p className="ds-u-color--muted">Loading&hellip;</p>;
  }
  if (lookupsError) {
    return (
      <Alert variation="error">
        <p className="ds-c-alert__text">
          Failed to load form options. Please refresh the page.
        </p>
      </Alert>
    );
  }

  return (
    <div className="ds-l-row">
      <div className="ds-l-col--12 ds-l-md-col--10">
        <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--0 ds-u-margin-bottom--3">
          Fields marked with a red asterisk{" "}
          <span aria-hidden="true" style={{ color: "#cd2026" }}>
            *
          </span>{" "}
          are required.
        </p>

        {/* Description */}
        <TextField
          name="description"
          label={req("Describe the issue")}
          hint={`At least ${MIN_DESCRIPTION_CHARS} characters.`}
          multiline
          rows={5}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          errorMessage={descriptionError || undefined}
          maxLength={5000}
        />

        {/* Actions taken to resolve — optional, sandbox parity */}
        <TextField
          name="actions_taken"
          label="Actions taken to resolve this complaint"
          hint="Steps you've already taken to address the issue."
          multiline
          rows={3}
          value={actionsTaken}
          onChange={(e) => setActionsTaken(e.target.value)}
          maxLength={2000}
          className="ds-u-margin-top--3"
        />

        {/* Incident date */}
        <TextField
          name="incident_date"
          label={req("When did this happen?")}
          hint="Date the issue occurred."
          type="date"
          value={incidentDate}
          onChange={(e) => setIncidentDate(e.target.value)}
          max={today.toISOString().slice(0, 10)}
          errorMessage={incidentDateError || undefined}
          className="ds-u-margin-top--3"
        />

        {/* Previous tracking ID */}
        <TextField
          name="previous_tracking_id"
          label="Previous complaint tracking ID"
          hint="Format: CM-YY-NNNNN (e.g. CM-26-00123)."
          value={prevTrackingId}
          onChange={(e) => setPrevTrackingId(e.target.value)}
          errorMessage={trackingIdError || undefined}
          className="ds-u-margin-top--3"
        />

        {/* Transaction type — only shown if filtered list is non-empty */}
        {transactionTypeRequired && (
          <Dropdown
            name="transaction_type_id"
            label={req("Transaction type")}
            hint="Choose the transaction this complaint relates to."
            value={String(transactionTypeId || "")}
            onChange={(e) => setTransactionTypeId(e.target.value)}
            options={[
              { label: "— Select one —", value: "" },
              ...filteredTransactionTypes.map((tt) => ({
                label: tt.name,
                value: String(tt.transaction_type_id),
              })),
            ]}
            className="ds-u-margin-top--3"
          />
        )}

        {/* Attachments */}
        <fieldset className="ds-c-fieldset ds-u-margin-top--4">
          <legend className="ds-c-label">Attachments</legend>
          <span className="ds-c-field__hint">
            Up to 25 MB per file. Allowed types:{" "}
            {allowedExts.length ? allowedExts.join(", ") : "see help"}. Pick
            a type before uploading each file.
          </span>

          {rows.length > 0 && (
            <ul className="asett-attach-list">
              {rows.map((r) => (
                <AttachmentRow
                  key={r.tempId}
                  row={r}
                  acceptAttr={acceptAttr}
                  attachmentTypeOptions={attachmentTypeOptions}
                  onPickType={(value) => handleRowPickType(r.tempId, value)}
                  onPickFile={(file) => handleRowPickFile(r.tempId, file)}
                  onRemove={() => handleRemoveRow(r.tempId)}
                />
              ))}
            </ul>
          )}

          <div className="ds-u-margin-top--2">
            <Button
              type="button"
              variation="ghost"
              onClick={handleAddRow}
              disabled={anyIncomplete}
            >
              + Add attachment
            </Button>
            {anyIncomplete && (
              <span className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-left--2">
                Finish or remove the row above first.
              </span>
            )}
          </div>
        </fieldset>
      </div>
    </div>
  );
}

// --- AttachmentRow ----------------------------------------------------------

function AttachmentRow({
  row,
  acceptAttr,
  attachmentTypeOptions,
  onPickType,
  onPickFile,
  onRemove,
}) {
  const filename = row.staged?.original_filename || row.file?.name || null;
  const sizeBytes = row.staged?.file_size_bytes ?? row.file?.size ?? 0;

  // Type dropdown is editable only while no file has been chosen and no
  // upload is in flight. Once we hit uploading/uploaded the type is locked
  // because the backend doesn't expose a mutation endpoint.
  const typeEditable = row.status === "init" || row.status === "has_type";

  // "Choose file" available when: type picked, no file yet (or in error).
  const canPickFile = row.status === "has_type" || row.status === "error";

  function handleFileChange(e) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (f) onPickFile(f);
  }

  return (
    <li className={`asett-attach-row asett-attach-row--${row.status}`}>
      {/* Type selector — own grid area, full width */}
      <div className="asett-attach-row__dropdown">
        <Dropdown
          name={`attachment_type_${row.tempId}`}
          label="Type"
          labelClassName="asett-sr-only"
          value={String(row.attachment_type_id || "")}
          onChange={(e) => onPickType(e.target.value)}
          options={[
            { label: "— Select type —", value: "" },
            ...attachmentTypeOptions,
          ]}
          disabled={!typeEditable}
        />
      </div>

      {/* Filename + status line — own grid area */}
      <div className="asett-attach-row__file">
        {filename ? (
          <>
            <strong>{filename}</strong>
            {sizeBytes > 0 && (
              <span className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-left--1">
                {formatBytes(sizeBytes)}
              </span>
            )}
          </>
        ) : (
          <span className="ds-u-color--muted ds-u-font-size--sm">
            No file selected yet.
          </span>
        )}

        {row.status === "uploading" && (
          <span className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-left--1">
            Uploading&hellip;
          </span>
        )}
        {row.status === "uploaded" && (
          <span className="asett-attach-row__check ds-u-margin-left--1" aria-label="Uploaded">
            ✓ Uploaded
          </span>
        )}
        {row.status === "error" && (
          <span className="asett-attach-row__error ds-u-display--block">
            {row.error}
          </span>
        )}
      </div>

      <div className="asett-attach-row__actions">
        {canPickFile && (
          <label className="ds-c-button ds-c-button--small">
            Choose file
            <input
              type="file"
              accept={acceptAttr}
              onChange={handleFileChange}
              hidden
            />
          </label>
        )}
        {row.status === "init" && (
          <span className="ds-u-color--muted ds-u-font-size--sm">
            Pick a type first
          </span>
        )}
        <Button
          type="button"
          variation="ghost"
          size="small"
          onClick={onRemove}
          disabled={row.status === "uploading"}
        >
          Remove
        </Button>
      </div>
    </li>
  );
}

// --- helpers ----------------------------------------------------------------

function formatBytes(n) {
  if (!n) return "";
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}