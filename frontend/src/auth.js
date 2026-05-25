// Token storage. sessionStorage = tab-scoped, cleared on tab close.
// We deliberately don't use localStorage: guest sessions are 30 min and
// reviewer sessions shouldn't survive browser restarts for a demo.

const GUEST_KEY = "asett.guestToken";
const ACCESS_KEY = "asett.accessToken";

export function getGuestToken() {
  return sessionStorage.getItem(GUEST_KEY);
}

export function setGuestToken(token) {
  if (token) {
    sessionStorage.setItem(GUEST_KEY, token);
  } else {
    sessionStorage.removeItem(GUEST_KEY);
  }
}

export function clearGuestToken() {
  sessionStorage.removeItem(GUEST_KEY);
}

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_KEY);
}

export function setAccessToken(token) {
  if (token) {
    sessionStorage.setItem(ACCESS_KEY, token);
  } else {
    sessionStorage.removeItem(ACCESS_KEY);
  }
}

export function clearAccessToken() {
  sessionStorage.removeItem(ACCESS_KEY);
}
