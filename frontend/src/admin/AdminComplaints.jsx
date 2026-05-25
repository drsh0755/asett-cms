import { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Dropdown, Alert, Button } from "@cmsgov/design-system";
import { api, ApiError } from "../api.js";
import { clearAccessToken } from "../auth.js";
import AdminChrome from "./AdminChrome.jsx";
import StatusBadge from "./StatusBadge.jsx";
import "./AdminComplaints.css";


// Reviewer dashboard. Lists submitted complaints. Filter by status, sort
// by date. Row click navigates to the detail view.
//
// Filter state lives in the URL (?status=&sort=) so the back button works
// and reviewers can share a filtered view via URL.


// Statuses surfaced in the reviewer UI. These are the only states
// the showcase flow exercises:
//   RECEIVED            — initial state after guest submits
//   APPROVED_FOR_INTAKE — reviewer clicked "Approve for Intake"
//   DENIED_FOR_INTAKE   — reviewer clicked "Deny for Intake"
//   NEEDS_MORE_INFO     — reviewer clicked "Needs More Info"
// Other backend statuses (DRAFT, SUBMITTED, UNDER_REVIEW, PENDING_FAE,
// WITHDRAWAL_PENDING, WITHDRAWN, REFERRED_OCR, CLOSED) are intentionally
// hidden — they aren't part of the showcase workflow.
const REVIEWER_STATUS_OPTIONS = [
  { code: "RECEIVED", label: "Received" },
  { code: "APPROVED_FOR_INTAKE", label: "Approve for Intake" },
  { code: "DENIED_FOR_INTAKE", label: "Deny for Intake" },
  { code: "NEEDS_MORE_INFO", label: "Needs More Info" },
];


export default function AdminComplaints() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const status = searchParams.get("status") || "";
  const sort = searchParams.get("sort") || "newest";

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.admin.listComplaints({
        status: status || undefined,
        sort,
      });
      setItems(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      // If token expired, force re-auth.
      if (err instanceof ApiError && err.status === 401) {
        clearAccessToken();
        navigate("/admin", { replace: true });
        return;
      }
      setError(
        err instanceof ApiError
          ? err.message
          : "Couldn't load complaints. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [status, sort, navigate]);

  useEffect(() => {
    fetchList();
  }, [fetchList]);

  function updateFilter(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next, { replace: true });
  }

  // Build the status filter options from our hardcoded reviewer list, not
  // from the backend lookup. The backend returns all 12 statuses; we only
  // want the 4 that this flow uses.
  const statusOptions = [
    { label: "All statuses", value: "" },
    ...REVIEWER_STATUS_OPTIONS.map((s) => ({
      label: s.label,
      value: s.code,
    })),
  ];

  return (
    <>
      <AdminChrome />
      <main
        id="main-content"
        tabIndex={-1}
        className="ds-l-container ds-u-padding-y--5"
      >
        <div className="ds-u-display--flex ds-u-justify-content--between ds-u-align-items--baseline ds-u-flex-wrap--wrap ds-u-margin-bottom--3">
          <h1 className="ds-u-margin--0">Complaints</h1>
          <span className="ds-u-color--muted ds-u-font-size--sm">
            {loading
              ? "Loading\u2026"
              : total === 1
                ? "1 complaint"
                : `${total} complaints`}
          </span>
        </div>

        <div className="ds-l-row ds-u-margin-bottom--3 asett-admin-filters">
          <div className="ds-l-col--12 ds-l-md-col--4">
            <Dropdown
              name="status"
              label="Status"
              value={status}
              onChange={(e) => updateFilter("status", e.target.value)}
              options={statusOptions}
            />
          </div>
          <div className="ds-l-col--12 ds-l-md-col--4">
            <Dropdown
              name="sort"
              label="Sort"
              value={sort}
              onChange={(e) => updateFilter("sort", e.target.value)}
              options={[
                { label: "Newest first", value: "newest" },
                { label: "Oldest first", value: "oldest" },
              ]}
            />
          </div>
        </div>

        {error && (
          <Alert variation="error" className="ds-u-margin-bottom--3">
            <p className="ds-c-alert__text">{error}</p>
            <Button
              variation="solid"
              size="small"
              onClick={fetchList}
              className="ds-u-margin-top--2"
            >
              Try again
            </Button>
          </Alert>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="asett-empty-state">
            <p className="ds-u-margin--0">
              No complaints match these filters.
            </p>
          </div>
        )}

        {items.length > 0 && (
          <div className="asett-table-wrap">
            <table className="ds-c-table ds-c-table--borderless asett-complaints-table">
              <thead>
                <tr>
                  <th scope="col">Tracking ID</th>
                  <th scope="col">Status</th>
                  <th scope="col">Type</th>
                  <th scope="col">Filed against</th>
                  <th scope="col">Filed by</th>
                  <th scope="col">Submitted</th>
                </tr>
              </thead>
              <tbody>
                {items.map((row) => (
                  <tr
                    key={row.complaint_id}
                    className="asett-complaint-row"
                    onClick={() =>
                      navigate(`/admin/complaints/${row.complaint_id}`)
                    }
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        navigate(`/admin/complaints/${row.complaint_id}`);
                      }
                    }}
                  >
                    <td>
                      <strong className="ds-u-color--primary">
                        {row.tracking_id || "—"}
                      </strong>
                    </td>
                    <td>
                      <StatusBadge
                        code={row.status_code}
                        name={row.status_name}
                      />
                    </td>
                    <td>{row.complaint_type_name || "—"}</td>
                    <td>{row.fae_organization_name || "—"}</td>
                    <td>{row.complainant_name || "—"}</td>
                    <td>{formatDate(row.submission_date || row.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </>
  );
}

function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}