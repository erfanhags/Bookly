
const API_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api";

export interface AuthUser {
  id: string;
  full_name: string;
  email: string | null;
  phone: string | null;
  role: "customer" | "business_owner";
  is_active: boolean;
}

interface AuthResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface RegisterData {
  full_name: string;
  email?: string;
  phone?: string;
  password: string;
  role: "customer" | "business_owner";
  business_name?: string;
  business_description?: string;
}

const TOKEN_KEY = "bookly_access_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function apiRequest<T>(
  path: string,
  body?: unknown,
  authenticated = false
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
  };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (authenticated) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;

  try {
    response = await fetch(`${API_URL}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("ارتباط با سرور برقرار نشد. وضعیت بک‌اند را بررسی کن.");
  }

  const result = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = result?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item: { msg?: string }) => item.msg || "").join("، ")
      : typeof detail === "string"
        ? detail
        : `خطا در ارتباط با سرور: ${response.status}`;

    throw new Error(message);
  }

  return result as T;
}

export function registerAccount(data: RegisterData) {
  return apiRequest<AuthResponse>("/auth/register", data);
}

export function loginAccount(identifier: string, password: string) {
  return apiRequest<AuthResponse>("/auth/login", {
    identifier,
    password,
  });
}

export function getCurrentUser() {
  return apiRequest<AuthUser>("/auth/me", undefined, true);
}
