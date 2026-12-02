const API_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api";

const TOKEN_KEY = "bookly_access_token";

export interface DashboardAnalytics {
  period: {
    from: string;
    to: string;
    timezone: string;
  };
  overview: {
    total_bookings: number;
    today_bookings: number;
    upcoming_bookings: number;
    paid_bookings: number;
    paid_revenue: number;
    currency: string;
  };
  booking_statuses: {
    pending: number;
    confirmed: number;
    cancelled: number;
    completed: number;
    expired: number;
  };
  daily_revenue: {
    date: string;
    amount: number;
  }[];
  popular_services: {
    service_id: string;
    service_name: string;
    booking_count: number;
    booking_value: number;
  }[];
}

export interface UpcomingBooking {
  booking_id: string;
  booking_code: string;
  status: string;
  customer_name: string;
  customer_phone: string;
  branch_name: string;
  service_name: string;
  starts_at: string;
  ends_at: string;
  amount: number;
  currency: string;
}

async function request<T>(path: string): Promise<T> {
  const token = localStorage.getItem(TOKEN_KEY);

  if (!token) {
    throw new Error("نشست شما منقضی شده است. دوباره وارد شوید.");
  }

  const response = await fetch(`${API_URL}${path}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
  });

  const result = await response.json().catch(() => null);

  if (response.status === 401) {
    throw new Error("نشست شما منقضی شده است. دوباره وارد شوید.");
  }

  if (!response.ok) {
    throw new Error(
      result?.detail || `خطا در دریافت اطلاعات (${response.status})`
    );
  }

  return result as T;
}

export function getDashboardAnalytics(from: string, to: string) {
  const params = new URLSearchParams({
    from_date: from,
    to_date: to,
  });

  return request<DashboardAnalytics>(
    `/business/dashboard/analytics?${params.toString()}`
  );
}

export function getUpcomingBookings(limit = 10) {
  return request<UpcomingBooking[]>(
    `/business/dashboard/upcoming?limit=${limit}`
  );
}
