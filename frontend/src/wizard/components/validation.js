// Format validators. Each returns null on valid (or empty for optional
// fields), or a user-facing error string on invalid.
// Required-ness is the caller's responsibility; these only validate format.

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
// Accepts: 1234567890, 123-456-7890, (123) 456-7890, 123.456.7890, +1...
// We strip non-digits and check for 10 digits (US) or 11 starting with 1.
const PHONE_DIGITS_OK = /^1?\d{10}$/;
const ZIP_RE = /^\d{5}(-\d{4})?$/;
const MI_RE = /^[A-Za-z]$/;

export function validateEmail(value) {
  if (!value) return null;
  if (!EMAIL_RE.test(value.trim())) return "Enter a valid email address.";
  return null;
}

export function validatePhone(value) {
  if (!value) return null;
  const digits = value.replace(/\D/g, "");
  if (!PHONE_DIGITS_OK.test(digits)) {
    return "Enter a 10-digit US phone number.";
  }
  return null;
}

export function validateZip(value) {
  if (!value) return null;
  if (!ZIP_RE.test(value.trim())) return "Enter a 5- or 9-digit ZIP code.";
  return null;
}

export function validateMI(value) {
  if (!value) return null;
  if (!MI_RE.test(value.trim())) return "Single letter only.";
  return null;
}

// Cheap required check — used for highlighting empty required fields.
export function isBlank(value) {
  return value == null || String(value).trim() === "";
}

// Format a 10-digit string into (XXX) XXX-XXXX as the user types.
// Strips non-digits, then formats; safe to call on partial input.
export function formatPhoneInput(value) {
  const digits = value.replace(/\D/g, "").slice(0, 10);
  if (digits.length === 0) return "";
  if (digits.length < 4) return `(${digits}`;
  if (digits.length < 7) return `(${digits.slice(0, 3)}) ${digits.slice(3)}`;
  return `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;
}
