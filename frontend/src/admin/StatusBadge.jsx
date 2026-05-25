// Color-coded status pill. Status codes are defined in the backend's
// complaint_statuses lookup. We map known codes to color variants; unknown
// codes fall back to a neutral grey.
//
// Labels here match the filter dropdown in AdminComplaints.jsx exactly,
// so a row's badge and the filter option for that same status read the
// same way.

const VARIANTS = {
  RECEIVED: {
    bg: "#e1f3f8",
    fg: "#205493",
    label: "Received",
  },
  APPROVED_FOR_INTAKE: {
    bg: "#e7f4e4",
    fg: "#2e8540",
    label: "Approve for Intake",
  },
  DENIED_FOR_INTAKE: {
    bg: "#f9dede",
    fg: "#981b1e",
    label: "Deny for Intake",
  },
  NEEDS_MORE_INFO: {
    bg: "#fff1d2",
    fg: "#8a6d1e",
    label: "Needs More Info",
  },
};

export default function StatusBadge({ code, name }) {
  const v = VARIANTS[code];
  const bg = v?.bg || "#f1f1f1";
  const fg = v?.fg || "#5b616b";
  const text = v?.label || name || code || "Unknown";

  return (
    <span
      className="asett-status-badge"
      style={{
        background: bg,
        color: fg,
      }}
    >
      {text}
    </span>
  );
}