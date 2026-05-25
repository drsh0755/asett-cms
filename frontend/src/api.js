// Thin fetch wrapper. Handles:
//   - JSON body encoding + Accept/Content-Type headers
//   - Optional Bearer auth (guest token or access token)
//   - Error normalization: every non-2xx throws ApiError with .status, .body
//   - Multipart for file uploads (skips JSON content-type)
//
// All requests are relative to /api/v1. In dev, Vite proxies /api -> :4000.
// In prod, FastAPI serves the SPA from the same origin, so same-origin always.

import { getAccessToken, getGuestToken } from "./auth.js";

const API_BASE = "/api/v1";

export class ApiError extends Error {
  constructor(message, status, body) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

// Picks the right token for the request. `auth` arg:
//   "guest"   -> guest token (wizard flow)
//   "access"  -> reviewer access token (admin flow)
//   "none"    -> no Authorization header
//   undefined -> no header
function authHeader(auth) {
  if (auth === "guest") {
    const t = getGuestToken();
    return t ? { Authorization: `Bearer ${t}` } : {};
  }
  if (auth === "access") {
    const t = getAccessToken();
    return t ? { Authorization: `Bearer ${t}` } : {};
  }
  return {};
}

async function parseResponse(res) {
  // Try JSON first; fall back to text for unexpected content types.
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
  const text = await res.text();
  return text || null;
}

async function request(path, { method = "GET", body, auth, headers } = {}) {
  const init = {
    method,
    headers: {
      Accept: "application/json",
      ...authHeader(auth),
      ...(headers || {}),
    },
  };

  if (body instanceof FormData) {
    // Browser will set the multipart boundary; do NOT set content-type.
    init.body = body;
  } else if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }

  const res = await fetch(`${API_BASE}${path}`, init);
  const parsed = await parseResponse(res);

  if (!res.ok) {
    // FastAPI errors are typically { detail: "..." } or { detail: [...] }.
    const message =
      (parsed && parsed.detail && typeof parsed.detail === "string"
        ? parsed.detail
        : null) ||
      (parsed && parsed.message) ||
      `Request failed: ${res.status} ${res.statusText}`;
    throw new ApiError(message, res.status, parsed);
  }

  return parsed;
}

// --- Public API surface -------------------------------------------------------
// Group by flow. Each function maps 1:1 to a backend endpoint.

export const api = {
  // Public
  lookups: () => request("/lookups"),

  // Guest verification + wizard
  guest: {
    startVerification: (email) =>
      request("/guest/start-verification", {
        method: "POST",
        body: { email },
      }),
    verifyCode: (verification_id, code) =>
      request("/guest/verify-code", {
        method: "POST",
        body: { verification_id, code },
      }),
    uploadAttachment: (file, attachment_type_id) => {
      const fd = new FormData();
      fd.append("file", file);
      if (attachment_type_id != null) {
        fd.append("attachment_type_id", String(attachment_type_id));
      }
      return request("/guest/attachments", {
        method: "POST",
        auth: "guest",
        body: fd,
      });
    },
    submitComplaint: (payload) =>
      request("/complaints", {
        method: "POST",
        auth: "guest",
        body: payload,
      }),
  },

  // Reviewer
  auth: {
    login: (email, password) =>
      request("/auth/login", {
        method: "POST",
        body: { email, password },
      }),
    verifyMfa: (challenge_id, numeric_code) =>
      request("/auth/login/verify-mfa", {
        method: "POST",
        body: { challenge_id, numeric_code },
      }),
  },

  admin: {
    listComplaints: ({ status, sort = "newest" } = {}) => {
      const params = new URLSearchParams();
      if (status) params.set("status", status);
      if (sort) params.set("sort", sort);
      const qs = params.toString();
      return request(`/admin/complaints${qs ? `?${qs}` : ""}`, {
        auth: "access",
      });
    },
    getComplaint: (id) =>
      request(`/admin/complaints/${id}`, { auth: "access" }),
    action: (id, action, notes) =>
      request(`/admin/complaints/${id}/action`, {
        method: "POST",
        auth: "access",
        body: { action, notes },
      }),
  },
};
