import { API_ORIGIN } from "../config";
const API_URL = API_ORIGIN;

export function getToken() {
  return localStorage.getItem("bookly_access_token");
}

export function logout() {
  localStorage.removeItem("bookly_access_token");
  localStorage.removeItem("bookly_user");
  window.location.href = "/";
}

export async function api<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();

  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  });

  const text = await response.text();
  let data: any = null;

  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }

  if (!response.ok) {
    if (response.status === 401 && token) {
      logout();
    }
    const detail =
      data?.detail ||
      data?.message ||
      `خطای سرور (${response.status})`;
    throw new Error(
      typeof detail === "string" ? detail : JSON.stringify(detail)
    );
  }

  return data as T;
}

// `identifier` is an email address or a phone number (what the API expects).
export async function login(identifier: string, password: string) {
  const result = await api<any>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ identifier, password }),
  });

  const token =
    result.access_token ||
    result.token ||
    result.data?.access_token;

  if (!token) throw new Error("توکن ورود از سرور دریافت نشد.");

  localStorage.setItem("bookly_access_token", token);
  return api<any>("/api/auth/me");
}

export async function register(payload: {
  full_name: string;
  email: string;
  phone: string;
  password: string;
  role: string;
}) {
  return api("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
