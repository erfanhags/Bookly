
import { api } from "./client";

export const customerApi = {
  myBookings: () => api("/api/bookings/my"),

  availability: (params: Record<string, string>) => {
    const query = new URLSearchParams(params);
    return api(`/api/bookings/availability?${query.toString()}`);
  },

  createBooking: (data: any) =>
    api("/api/bookings", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  cancelBooking: (id: string) =>
    api(`/api/bookings/${id}/cancel`, { method: "POST" }),

  createPayment: (bookingId: string, idempotencyKey: string) =>
    api("/api/payments", {
      method: "POST",
      body: JSON.stringify({
        booking_id: bookingId,
        idempotency_key: idempotencyKey,
      }),
    }),

  payments: () => api("/api/payments/my"),

  createReview: (data: any) =>
    api("/api/reviews", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};
