import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  Search, MapPin, Clock, CalendarDays, ArrowRight,
  Building2, UserRound, CheckCircle2, RefreshCw
} from "lucide-react";
import "./CustomerExperience.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

type Branch = {
  id: string;
  name: string;
  address?: string;
  city?: string;
};

type Service = {
  id: string;
  name: string;
  description?: string;
  duration_minutes?: number;
  price_amount?: number;
  currency?: string;
};

type Business = {
  id: string;
  name: string;
  description?: string;
  phone?: string;
  branches: Branch[];
  services: Service[];
};

type Employee = {
  id: string;
  full_name: string;
  job_title?: string;
};

type Slot = {
  starts_at: string;
  ends_at?: string;
  available?: boolean;
  employee_id?: string;
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("bookly_access_token");

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : "در انجام درخواست مشکلی پیش آمد";
    throw new Error(message);
  }

  return data as T;
}

function getItems<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[];

  if (data && typeof data === "object") {
    const object = data as Record<string, unknown>;

    if (Array.isArray(object.items)) return object.items as T[];
    if (Array.isArray(object.results)) return object.results as T[];
    if (Array.isArray(object.data)) return object.data as T[];
  }

  return [];
}

function formatPrice(price?: number, currency?: string) {
  if (price === undefined || price === null) return "قیمت نامشخص";

  return `${new Intl.NumberFormat("fa-IR").format(price)} ${
    currency === "IRR" ? "ریال" : currency || ""
  }`;
}

function formatTime(value: string) {
  const date = new Date(value);
  return date.toLocaleTimeString("fa-IR", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function CustomerExperience() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedBusiness, setSelectedBusiness] = useState<Business | null>(null);
  const [branchId, setBranchId] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [employees, setEmployees] = useState<Employee[]>([]);

  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [slots, setSlots] = useState<Slot[]>([]);
  const [selectedSlot, setSelectedSlot] = useState("");

  const [loadingSlots, setLoadingSlots] = useState(false);
  const [bookingLoading, setBookingLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

  const selectedService = useMemo(
    () => selectedBusiness?.services.find((item) => item.id === serviceId),
    [selectedBusiness, serviceId]
  );

  async function loadBusinesses() {
    setLoading(true);
    setError("");

    try {
      const params = new URLSearchParams();

      if (search.trim()) params.set("q", search.trim());
      if (city.trim()) params.set("city", city.trim());

      const query = params.toString();
      const result = await request<unknown>(
        `/api/public/businesses${query ? `?${query}` : ""}`
      );

      setBusinesses(getItems<Business>(result));
    } catch (err) {
      setError(err instanceof Error ? err.message : "خطا در دریافت کسب‌وکارها");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadBusinesses();
  }, []);

  async function openBusiness(business: Business) {
    setSelectedBusiness(business);
    setBranchId(business.branches[0]?.id || "");
    setServiceId(business.services[0]?.id || "");
    setEmployeeId("");
    setEmployees([]);
    setSlots([]);
    setSelectedSlot("");
    setSuccessMessage("");
    setError("");

    if (business.branches[0]?.id) {
      await loadEmployees(business.branches[0].id);
    }
  }

  async function loadEmployees(id: string) {
    try {
      const result = await request<unknown>(
        `/api/public/branches/${id}/employees`
      );
      setEmployees(getItems<Employee>(result));
    } catch {
      setEmployees([]);
    }
  }

  async function changeBranch(id: string) {
    setBranchId(id);
    setEmployeeId("");
    setSelectedSlot("");
    setSlots([]);
    await loadEmployees(id);
  }

  async function loadAvailability() {
    if (!branchId || !serviceId || !date) {
      setError("ابتدا شعبه، خدمت و تاریخ را انتخاب کن.");
      return;
    }

    setLoadingSlots(true);
    setError("");
    setSlots([]);
    setSelectedSlot("");

    try {
      const params = new URLSearchParams({
        branch_id: branchId,
        service_id: serviceId,
        date,
      });

      if (employeeId) params.set("employee_id", employeeId);

      const result = await request<unknown>(
        `/api/bookings/availability?${params.toString()}`
      );

      const data = result as Record<string, unknown>;
      const rawSlots = getItems<Slot>(result);

      const normalized =
        rawSlots.length > 0
          ? rawSlots
          : Array.isArray(data.available_slots)
            ? (data.available_slots as Slot[])
            : Array.isArray(data.slots)
              ? (data.slots as Slot[])
              : [];

      setSlots(normalized);

      if (normalized.length === 0) {
        setError("برای این روز زمان آزادی پیدا نشد.");
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "دریافت زمان‌های آزاد ناموفق بود"
      );
    } finally {
      setLoadingSlots(false);
    }
  }

  async function submitBooking(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!localStorage.getItem("bookly_access_token")) {
      setError("برای ثبت رزرو ابتدا وارد حساب کاربری شو.");
      return;
    }

    if (!selectedBusiness || !selectedSlot || !branchId || !serviceId) {
      setError("اطلاعات رزرو کامل نیست.");
      return;
    }

    setBookingLoading(true);
    setError("");
    setSuccessMessage("");

    try {
      const result = await request<Record<string, unknown>>("/api/bookings", {
        method: "POST",
        body: JSON.stringify({
          branch_id: branchId,
          service_id: serviceId,
          employee_id: employeeId || null,
          starts_at: selectedSlot,
        }),
      });

      const bookingId = result.id || result.booking_id;

      setSuccessMessage(
        `رزرو با موفقیت ثبت شد${bookingId ? `؛ کد رزرو: ${String(bookingId)}` : ""}`
      );

      setSelectedSlot("");
      setSlots([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "ثبت رزرو ناموفق بود");
    } finally {
      setBookingLoading(false);
    }
  }

  if (selectedBusiness) {
    return (
      <main className="customer-page" dir="rtl">
        <div className="customer-topbar">
          <button
            className="back-button"
            onClick={() => {
              setSelectedBusiness(null);
              setError("");
              setSuccessMessage("");
            }}
          >
            <ArrowRight size={18} />
            بازگشت به کسب‌وکارها
          </button>
          <span className="brand-name">Bookly</span>
        </div>

        <section className="booking-layout">
          <div className="booking-main">
            <div className="business-heading">
              <div className="business-icon">
                <Building2 size={30} />
              </div>
              <div>
                <h1>{selectedBusiness.name}</h1>
                <p>
                  {selectedBusiness.description ||
                    "برای رزرو خدمت موردنظر خود اقدام کنید."}
                </p>
              </div>
            </div>

            <form onSubmit={submitBooking} className="booking-form">
              <h2>اطلاعات رزرو</h2>

              <label>
                <span><MapPin size={16} /> انتخاب شعبه</span>
                <select
                  value={branchId}
                  onChange={(event) => void changeBranch(event.target.value)}
                  required
                >
                  {selectedBusiness.branches.map((branch) => (
                    <option key={branch.id} value={branch.id}>
                      {branch.name} {branch.city ? `- ${branch.city}` : ""}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                <span>انتخاب خدمت</span>
                <select
                  value={serviceId}
                  onChange={(event) => {
                    setServiceId(event.target.value);
                    setSlots([]);
                    setSelectedSlot("");
                  }}
                  required
                >
                  {selectedBusiness.services.map((service) => (
                    <option key={service.id} value={service.id}>
                      {service.name} - {formatPrice(service.price_amount, service.currency)}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                <span><UserRound size={16} /> انتخاب کارمند</span>
                <select
                  value={employeeId}
                  onChange={(event) => {
                    setEmployeeId(event.target.value);
                    setSlots([]);
                    setSelectedSlot("");
                  }}
                >
                  <option value="">فرقی نمی‌کند</option>
                  {employees.map((employee) => (
                    <option key={employee.id} value={employee.id}>
                      {employee.full_name}
                      {employee.job_title ? ` - ${employee.job_title}` : ""}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                <span><CalendarDays size={16} /> تاریخ رزرو</span>
                <input
                  type="date"
                  value={date}
                  min={new Date().toISOString().slice(0, 10)}
                  onChange={(event) => {
                    setDate(event.target.value);
                    setSlots([]);
                    setSelectedSlot("");
                  }}
                  required
                />
              </label>

              <button
                type="button"
                className="availability-button"
                onClick={() => void loadAvailability()}
                disabled={loadingSlots}
              >
                {loadingSlots
                  ? <RefreshCw className="spin" size={18} />
                  : <Clock size={18} />}
                نمایش ساعت‌های آزاد
              </button>

              {slots.length > 0 && (
                <div className="slots-section">
                  <h3>یک ساعت را انتخاب کن</h3>
                  <div className="slots-grid">
                    {slots.map((slot, index) => {
                      const time = slot.starts_at;
                      const active = selectedSlot === time;

                      return (
                        <button
                          type="button"
                          key={`${time}-${index}`}
                          className={`slot-button ${active ? "selected" : ""}`}
                          onClick={() => setSelectedSlot(time)}
                        >
                          {formatTime(time)}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {error && <div className="customer-error">{error}</div>}

              {successMessage && (
                <div className="customer-success">
                  <CheckCircle2 size={18} />
                  {successMessage}
                </div>
              )}

              <button
                className="submit-booking"
                type="submit"
                disabled={bookingLoading || !selectedSlot}
              >
                {bookingLoading ? "در حال ثبت رزرو..." : "ثبت رزرو"}
              </button>
            </form>
          </div>

          <aside className="booking-summary">
            <h3>خلاصه انتخاب</h3>

            <div className="summary-row">
              <span>کسب‌وکار</span>
              <strong>{selectedBusiness.name}</strong>
            </div>

            <div className="summary-row">
              <span>شعبه</span>
              <strong>
                {selectedBusiness.branches.find((item) => item.id === branchId)?.name ||
                  "انتخاب نشده"}
              </strong>
            </div>

            <div className="summary-row">
              <span>خدمت</span>
              <strong>{selectedService?.name || "انتخاب نشده"}</strong>
            </div>

            <div className="summary-row">
              <span>مدت</span>
              <strong>
                {selectedService?.duration_minutes
                  ? `${selectedService.duration_minutes} دقیقه`
                  : "نامشخص"}
              </strong>
            </div>

            <div className="summary-price">
              <span>مبلغ خدمت</span>
              <strong>
                {formatPrice(selectedService?.price_amount, selectedService?.currency)}
              </strong>
            </div>

            <p className="summary-note">
              ثبت نهایی رزرو پس از تأیید سرور انجام می‌شود.
            </p>
          </aside>
        </section>
      </main>
    );
  }

  return (
    <>
      <main className="customer-page" dir="rtl">
        <header className="customer-hero">
          <div className="customer-topbar">
            <span className="brand-name">Bookly</span>
            <span className="customer-tagline">رزرو آسان، سریع و مطمئن</span>
          </div>

          <div className="hero-content">
            <span className="hero-eyebrow">به بوکلی خوش آمدی</span>
            <h1>خدمت موردنظرت رو پیدا کن</h1>
            <p>کسب‌وکارها را جست‌وجو کن و زمان مناسب خودت را رزرو کن.</p>

            <form
              className="business-search"
              onSubmit={(event) => {
                event.preventDefault();
                void loadBusinesses();
              }}
            >
              <Search size={21} />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="نام سالن، کلینیک، آرایشگاه و..."
              />
              <input
                value={city}
                onChange={(event) => setCity(event.target.value)}
                placeholder="شهر"
                className="city-search"
              />
              <button type="submit">جست‌وجو</button>
            </form>
          </div>
        </header>

        <section className="business-results">
          <div className="results-heading">
            <div>
              <h2>کسب‌وکارها</h2>
              <p>از میان کسب‌وکارهای فعال انتخاب کن.</p>
            </div>
            <span>{businesses.length.toLocaleString("fa-IR")} نتیجه</span>
          </div>

          {loading && (
            <div className="empty-state">در حال دریافت کسب‌وکارها...</div>
          )}

          {!loading && error && (
            <div className="customer-error">{error}</div>
          )}

          {!loading && businesses.length === 0 && !error && (
            <div className="empty-state">
              هنوز کسب‌وکاری برای نمایش وجود ندارد.
            </div>
          )}

          <div className="business-grid">
            {businesses.map((business) => (
              <article className="customer-business-card" key={business.id}>
                <div className="card-icon"><Building2 size={28} /></div>

                <div className="business-card-content">
                  <h3>{business.name}</h3>
                  <p>
                    {business.description ||
                      "ارائه خدمات با امکان رزرو آنلاین"}
                  </p>

                  <div className="business-card-meta">
                    <span>
                      <MapPin size={14} />
                      {business.branches[0]?.city || "موقعیت ثبت نشده"}
                    </span>
                    <span>
                      <CalendarDays size={14} />
                      {business.services.length} خدمت
                    </span>
                  </div>
                </div>

                <button
                  className="view-business"
                  onClick={() => void openBusiness(business)}
                  disabled={!business.branches.length || !business.services.length}
                >
                  مشاهده و رزرو
                  <ArrowRight size={16} />
                </button>
              </article>
            ))}
          </div>
        </section>
      </main>
    </>
  );
}



