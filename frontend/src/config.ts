// Single source of truth for the backend address.
//
//   VITE_API_URL       server origin, e.g. http://127.0.0.1:8000   (preferred)
//   VITE_API_BASE_URL  legacy: origin + "/api"; still understood
//
// Previously different files read different variables, so setting only one of
// them silently broke half of the app.
const legacyBase = import.meta.env.VITE_API_BASE_URL as string | undefined;

export const API_ORIGIN = (
  (import.meta.env.VITE_API_URL as string | undefined) ||
  legacyBase?.replace(/\/api\/?$/, "") ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const API_BASE = `${API_ORIGIN}/api`;
