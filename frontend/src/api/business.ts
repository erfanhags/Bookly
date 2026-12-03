
import { api } from "./client";

export const businessApi = {
  me: () => api("/api/business/me"),
  updateMe: (data: any) =>
    api("/api/business/me", {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  summary: () => api("/api/business/dashboard/summary"),
  analytics: () => api("/api/business/dashboard/analytics"),
  upcoming: () => api("/api/business/dashboard/upcoming"),

  bookings: () => api("/api/business/bookings"),
  updateBooking: (id: string, status: string) =>
    api(`/api/business/bookings/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  branches: () => api("/api/business/branches"),
  createBranch: (data: any) =>
    api("/api/business/branches", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateBranch: (id: string, data: any) =>
    api(`/api/business/branches/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteBranch: (id: string) =>
    api(`/api/business/branches/${id}`, { method: "DELETE" }),

  services: () => api("/api/business/services"),
  createService: (data: any) =>
    api("/api/business/services", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateService: (id: string, data: any) =>
    api(`/api/business/services/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteService: (id: string) =>
    api(`/api/business/services/${id}`, { method: "DELETE" }),

  employees: () => api("/api/business/employees"),
  createEmployee: (data: any) =>
    api("/api/business/employees", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateEmployee: (id: string, data: any) =>
    api(`/api/business/employees/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteEmployee: (id: string) =>
    api(`/api/business/employees/${id}`, { method: "DELETE" }),

  workingHours: (branchId: string) =>
    api(`/api/business/branches/${branchId}/working-hours`),
  saveWorkingHours: (branchId: string, data: any) =>
    api(`/api/business/branches/${branchId}/working-hours`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  employeeHours: (employeeId: string) =>
    api(`/api/business/employees/${employeeId}/working-hours`),
  saveEmployeeHours: (employeeId: string, data: any) =>
    api(`/api/business/employees/${employeeId}/working-hours`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  timeOff: () => api("/api/business/time-off"),
  createTimeOff: (data: any) =>
    api("/api/business/time-off", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  deleteTimeOff: (id: string) =>
    api(`/api/business/time-off/${id}`, { method: "DELETE" }),

  payments: () => api("/api/payments/my"),
  notifications: () => api("/api/notifications/my"),
  unreadCount: () => api("/api/notifications/unread-count"),
  readNotification: (id: string) =>
    api(`/api/notifications/${id}/read`, { method: "PATCH" }),
  readAllNotifications: () =>
    api("/api/notifications/read-all", { method: "PATCH" }),
};
