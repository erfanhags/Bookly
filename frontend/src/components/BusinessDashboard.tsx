
import { API_BASE } from "../config";
import { useEffect, useState, type FormEvent } from "react";
import {
  LayoutDashboard, CalendarDays, MapPin, Scissors, Users, Clock,
  Building2, Settings, LogOut, Plus, Pencil, Trash2, Check,
  X, RefreshCw, LoaderCircle, TrendingUp, Wallet, CalendarCheck,
  Menu, ChevronLeft
} from "lucide-react";
import "./BusinessDashboard.css";

const API = API_BASE;

type Tab =
  | "overview"
  | "bookings"
  | "branches"
  | "services"
  | "employees"
  | "hours"
  | "settings";

type Item = Record<string, any>;

const navigation: { id: Tab; label: string; icon: any }[] = [
  { id: "overview", label: "داشبورد", icon: LayoutDashboard },
  { id: "bookings", label: "مدیریت نوبت‌ها", icon: CalendarDays },
  { id: "branches", label: "شعبه‌ها", icon: MapPin },
  { id: "services", label: "خدمات و قیمت‌ها", icon: Scissors },
  { id: "employees", label: "کارکنان", icon: Users },
  { id: "hours", label: "ساعات کاری", icon: Clock },
  { id: "settings", label: "اطلاعات کسب‌وکار", icon: Settings },
];

const weekdays = [
  "شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه",
  "چهارشنبه", "پنجشنبه", "جمعه"
];

const emptyBranch = {
  name: "", address: "", city: "", country_code: "IR",
  phone: "", timezone: "Asia/Tehran",
  latitude: "", longitude: ""
};

const emptyService = {
  name: "", description: "", duration_minutes: 30,
  price_amount: 0, currency: "IRR"
};

const emptyEmployee = {
  full_name: "", phone: "", job_title: ""
};

const emptyBusiness = {
  name: "", description: "", contact_phone: "",
  contact_email: "", website: ""
};

function money(value: number, currency = "IRR") {
  return new Intl.NumberFormat("fa-IR").format(value || 0) +
    (currency === "IRR" ? " ریال" : ` ${currency}`);
}

export default function BusinessDashboard({
  onLogout
}: {
  onLogout: () => void;
}) {
  const [tab, setTab] = useState<Tab>("overview");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [business, setBusiness] = useState<Item>(emptyBusiness);
  const [branches, setBranches] = useState<Item[]>([]);
  const [services, setServices] = useState<Item[]>([]);
  const [employees, setEmployees] = useState<Item[]>([]);
  const [bookings, setBookings] = useState<Item[]>([]);
  const [analytics, setAnalytics] = useState<Item | null>(null);
  const [selectedBranch, setSelectedBranch] = useState("");
  const [hours, setHours] = useState<Item[]>([]);
  const [editing, setEditing] = useState<Item | null>(null);
  const [formType, setFormType] = useState<"branch" | "service" | "employee" | "none">("none");

  const [branchForm, setBranchForm] = useState({ ...emptyBranch });
  const [serviceForm, setServiceForm] = useState({ ...emptyService });
  const [employeeForm, setEmployeeForm] = useState({ ...emptyEmployee });
  const [businessForm, setBusinessForm] = useState({ ...emptyBusiness });

  const [dateFrom, setDateFrom] = useState(
    new Date(Date.now() - 30 * 86400000).toISOString().slice(0, 10)
  );
  const [dateTo, setDateTo] = useState(
    new Date().toISOString().slice(0, 10)
  );

  const token = localStorage.getItem("bookly_access_token");

  async function api(path: string, method = "GET", body?: unknown) {
    const response = await fetch(`${API}${path}`, {
      method,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {})
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : `خطا در درخواست (${response.status})`
      );
    }
    return data;
  }

  function extract(data: any, key: string): Item[] {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.[key])) return data[key];
    return [];
  }

  async function loadAll() {
    setLoading(true);
    setError("");

    try {
      const results = await Promise.allSettled([
        api("/business/me"),
        api("/business/branches"),
        api("/business/services"),
        api("/business/employees"),
        api("/business/bookings"),
        api(`/business/dashboard/analytics?from_date=${dateFrom}&to_date=${dateTo}`)
      ]);

      if (results[0].status === "fulfilled") {
        const value = results[0].value.business ?? results[0].value;
        setBusiness(value);
        setBusinessForm({
          name: value.name ?? "",
          description: value.description ?? "",
          contact_phone: value.contact_phone ?? "",
          contact_email: value.contact_email ?? "",
          website: value.website ?? ""
        });
      }

      if (results[1].status === "fulfilled") {
        const list = extract(results[1].value, "branches");
        setBranches(list);
        if (!selectedBranch && list.length) {
          setSelectedBranch(list[0].id);
        }
      }

      if (results[2].status === "fulfilled") {
        setServices(extract(results[2].value, "services"));
      }

      if (results[3].status === "fulfilled") {
        setEmployees(extract(results[3].value, "employees"));
      }

      if (results[4].status === "fulfilled") {
        setBookings(extract(results[4].value, "bookings"));
      }

      if (results[5].status === "fulfilled") {
        setAnalytics(results[5].value);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  async function loadHours(branchId: string) {
    if (!branchId) return;
    try {
      const data = await api(`/business/branches/${branchId}/working-hours`);
      setHours(extract(data, "working_hours").length
        ? extract(data, "working_hours")
        : extract(data, "hours"));
    } catch (e) {
      setHours([]);
      setError(e instanceof Error ? e.message : "دریافت ساعات کاری ناموفق بود");
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (selectedBranch) loadHours(selectedBranch);
  }, [selectedBranch]);

  useEffect(() => {
    if (tab === "overview") {
      api(`/business/dashboard/analytics?from_date=${dateFrom}&to_date=${dateTo}`)
        .then(setAnalytics)
        .catch(() => {});
    }
  }, [dateFrom, dateTo]);

  function notify(text: string) {
    setMessage(text);
    setError("");
    window.setTimeout(() => setMessage(""), 3500);
  }

  function openForm(type: "branch" | "service" | "employee", item?: Item) {
    setEditing(item ?? null);
    setFormType(type);

    if (type === "branch") {
      setBranchForm(item ? {
        name: item.name ?? "",
        address: item.address ?? "",
        city: item.city ?? "",
        country_code: item.country_code ?? "IR",
        phone: item.phone ?? "",
        timezone: item.timezone ?? "Asia/Tehran",
        latitude: item.latitude ?? "",
        longitude: item.longitude ?? ""
      } : { ...emptyBranch });
    }

    if (type === "service") {
      setServiceForm(item ? {
        name: item.name ?? "",
        description: item.description ?? "",
        duration_minutes: item.duration_minutes ?? 30,
        price_amount: item.price_amount ?? 0,
        currency: item.currency ?? "IRR"
      } : { ...emptyService });
    }

    if (type === "employee") {
      setEmployeeForm(item ? {
        full_name: item.full_name ?? "",
        phone: item.phone ?? "",
        job_title: item.job_title ?? ""
      } : { ...emptyEmployee });
    }
  }

  async function saveBranch(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        ...branchForm,
        latitude: branchForm.latitude === "" ? null : Number(branchForm.latitude),
        longitude: branchForm.longitude === "" ? null : Number(branchForm.longitude),
        phone: branchForm.phone || null
      };

      if (editing?.id) {
        await api(`/business/branches/${editing.id}`, "PATCH", payload);
      } else {
        await api("/business/branches", "POST", payload);
      }

      setFormType("none");
      await loadAll();
      notify("شعبه ذخیره شد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره شعبه ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function saveService(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        ...serviceForm,
        duration_minutes: Number(serviceForm.duration_minutes),
        price_amount: Number(serviceForm.price_amount)
      };

      if (editing?.id) {
        await api(`/business/services/${editing.id}`, "PATCH", payload);
      } else {
        await api("/business/services", "POST", payload);
      }

      setFormType("none");
      await loadAll();
      notify("خدمت ذخیره شد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره خدمت ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function saveEmployee(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        ...employeeForm,
        phone: employeeForm.phone || null,
        job_title: employeeForm.job_title || null
      };

      if (editing?.id) {
        await api(`/business/employees/${editing.id}`, "PATCH", payload);
      } else {
        await api("/business/employees", "POST", payload);
      }

      setFormType("none");
      await loadAll();
      notify("کارمند ذخیره شد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره کارمند ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function removeItem(type: "branches" | "services" | "employees", id: string) {
    if (!window.confirm("از حذف این مورد مطمئنی؟")) return;
    setLoading(true);
    try {
      await api(`/business/${type}/${id}`, "DELETE");
      await loadAll();
      notify("مورد انتخاب‌شده حذف شد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "حذف ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function changeBookingStatus(id: string, status: string) {
    setLoading(true);
    try {
      await api(`/business/bookings/${id}/status`, "PATCH", { status });
      await loadAll();
      notify("وضعیت نوبت تغییر کرد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "تغییر وضعیت ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function saveBusiness(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await api("/business/me", "PATCH", {
        ...businessForm,
        description: businessForm.description || null,
        contact_phone: businessForm.contact_phone || null,
        contact_email: businessForm.contact_email || null,
        website: businessForm.website || null
      });
      notify("اطلاعات کسب‌وکار به‌روزرسانی شد.");
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره اطلاعات ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  async function saveWorkingHours(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      // One atomic PUT that replaces all hours of the branch. (The old code
      // POSTed every row on each save, which created duplicates.)
      await api(`/business/branches/${selectedBranch}/working-hours`, "PUT", {
        hours: hours
          .filter(h => h.start_time && h.end_time)
          .map(h => ({
            weekday: Number(h.weekday),
            start_time: h.start_time,
            end_time: h.end_time
          }))
      });
      await loadHours(selectedBranch);
      notify("ساعات کاری ذخیره شد.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره ساعات کاری ناموفق بود");
    } finally {
      setLoading(false);
    }
  }

  const title = navigation.find(x => x.id === tab)?.label ?? "داشبورد";

  function pageHeader(subtitle: string) {
    return (
      <div className="bd-page-header">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <button className="bd-refresh" onClick={loadAll} disabled={loading}>
          <RefreshCw size={17} className={loading ? "bd-spin" : ""} />
          به‌روزرسانی
        </button>
      </div>
    );
  }

  function modalForm() {
    if (formType === "none") return null;

    return (
      <div className="bd-modal-backdrop" onClick={() => setFormType("none")}>
        <div className="bd-modal" onClick={e => e.stopPropagation()}>
          <div className="bd-modal-header">
            <h2>{editing ? "ویرایش" : "افزودن"} {
              formType === "branch" ? "شعبه" :
              formType === "service" ? "خدمت" : "کارمند"
            }</h2>
            <button onClick={() => setFormType("none")}><X /></button>
          </div>

          {formType === "branch" && (
            <form onSubmit={saveBranch} className="bd-form">
              <label>نام شعبه *</label>
              <input required value={branchForm.name}
                onChange={e => setBranchForm({ ...branchForm, name: e.target.value })} />
              <label>شهر *</label>
              <input required value={branchForm.city}
                onChange={e => setBranchForm({ ...branchForm, city: e.target.value })} />
              <label>آدرس *</label>
              <textarea required value={branchForm.address}
                onChange={e => setBranchForm({ ...branchForm, address: e.target.value })} />
              <label>شماره تماس</label>
              <input value={branchForm.phone}
                onChange={e => setBranchForm({ ...branchForm, phone: e.target.value })} />
              <div className="bd-two-columns">
                <div><label>عرض جغرافیایی</label><input type="number" step="any"
                  value={branchForm.latitude}
                  onChange={e => setBranchForm({ ...branchForm, latitude: e.target.value })} /></div>
                <div><label>طول جغرافیایی</label><input type="number" step="any"
                  value={branchForm.longitude}
                  onChange={e => setBranchForm({ ...branchForm, longitude: e.target.value })} /></div>
              </div>
              <label>منطقه زمانی</label>
              <select value={branchForm.timezone}
                onChange={e => setBranchForm({ ...branchForm, timezone: e.target.value })}>
                <option value="Asia/Tehran">تهران</option>
                <option value="Europe/Berlin">برلین</option>
                <option value="UTC">UTC</option>
              </select>
              <button className="bd-primary" disabled={loading}>
                {loading ? <LoaderCircle className="bd-spin" /> : <Check size={18} />}
                ذخیره شعبه
              </button>
            </form>
          )}

          {formType === "service" && (
            <form onSubmit={saveService} className="bd-form">
              <label>نام خدمت *</label>
              <input required value={serviceForm.name}
                onChange={e => setServiceForm({ ...serviceForm, name: e.target.value })} />
              <label>توضیحات</label>
              <textarea value={serviceForm.description}
                onChange={e => setServiceForm({ ...serviceForm, description: e.target.value })} />
              <div className="bd-two-columns">
                <div><label>مدت (دقیقه)</label><input type="number" min="5" required
                  value={serviceForm.duration_minutes}
                  onChange={e => setServiceForm({ ...serviceForm, duration_minutes: Number(e.target.value) })} /></div>
                <div><label>قیمت</label><input type="number" min="0" required
                  value={serviceForm.price_amount}
                  onChange={e => setServiceForm({ ...serviceForm, price_amount: Number(e.target.value) })} /></div>
              </div>
              <label>واحد پول</label>
              <select value={serviceForm.currency}
                onChange={e => setServiceForm({ ...serviceForm, currency: e.target.value })}>
                <option value="IRR">ریال</option>
                <option value="USD">دلار</option>
                <option value="EUR">یورو</option>
              </select>
              <button className="bd-primary" disabled={loading}>
                {loading ? <LoaderCircle className="bd-spin" /> : <Check size={18} />}
                ذخیره خدمت
              </button>
            </form>
          )}

          {formType === "employee" && (
            <form onSubmit={saveEmployee} className="bd-form">
              <label>نام و نام خانوادگی *</label>
              <input required value={employeeForm.full_name}
                onChange={e => setEmployeeForm({ ...employeeForm, full_name: e.target.value })} />
              <label>شماره تماس</label>
              <input value={employeeForm.phone}
                onChange={e => setEmployeeForm({ ...employeeForm, phone: e.target.value })} />
              <label>عنوان شغلی</label>
              <input value={employeeForm.job_title}
                onChange={e => setEmployeeForm({ ...employeeForm, job_title: e.target.value })} />
              <button className="bd-primary" disabled={loading}>
                {loading ? <LoaderCircle className="bd-spin" /> : <Check size={18} />}
                ذخیره کارمند
              </button>
            </form>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="business-dashboard">
      <aside className={`bd-sidebar ${mobileMenu ? "bd-sidebar-open" : ""}`}>
        <div className="bd-brand">
          <div className="bd-brand-icon"><Building2 size={25} /></div>
          <div><strong>Bookly</strong><small>پنل مدیریت کسب‌وکار</small></div>
        </div>

        <div className="bd-business-mini">
          <div className="bd-avatar">{(business.name || "B").charAt(0)}</div>
          <div><strong>{business.name || "کسب‌وکار من"}</strong><small>مدیریت مجموعه</small></div>
        </div>

        <span className="bd-nav-label">مدیریت</span>
        <nav className="bd-nav">
          {navigation.map(item => {
            const Icon = item.icon;
            return (
              <button key={item.id}
                className={tab === item.id ? "active" : ""}
                onClick={() => { setTab(item.id); setMobileMenu(false); setFormType("none"); }}>
                <Icon size={19} />
                <span>{item.label}</span>
                {tab === item.id && <ChevronLeft size={17} />}
              </button>
            );
          })}
        </nav>

        <div className="bd-sidebar-bottom">
          <button onClick={onLogout}><LogOut size={18} /> خروج از حساب</button>
        </div>
      </aside>

      {mobileMenu && <div className="bd-mobile-overlay" onClick={() => setMobileMenu(false)} />}

      <main className="bd-main">
        <header className="bd-topbar">
          <button className="bd-mobile-menu" onClick={() => setMobileMenu(!mobileMenu)}>
            <Menu />
          </button>
          <div className="bd-topbar-title">پنل مدیریت</div>
          <div className="bd-topbar-right">
            <span>{business.name || "کسب‌وکار من"}</span>
            <div className="bd-avatar small">{(business.name || "B").charAt(0)}</div>
          </div>
        </header>

        <div className="bd-content">
          {error && <div className="bd-alert error"><X size={18} />{error}<button onClick={() => setError("")}><X size={16} /></button></div>}
          {message && <div className="bd-alert success"><Check size={18} />{message}</div>}

          {tab === "overview" && (
            <>
              {pageHeader("نمای کلی عملکرد و وضعیت کسب‌وکار شما")}
              <div className="bd-date-filter">
                <span>بازه گزارش:</span>
                <label>از <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} /></label>
                <label>تا <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} /></label>
              </div>

              <div className="bd-stats-grid">
                <div className="bd-stat-card">
                  <div className="bd-stat-icon purple"><CalendarCheck /></div>
                  <span>کل نوبت‌ها</span>
                  <strong>{analytics?.overview?.total_bookings ?? 0}</strong>
                  <small>در بازه انتخابی</small>
                </div>
                <div className="bd-stat-card">
                  <div className="bd-stat-icon blue"><CalendarDays /></div>
                  <span>نوبت‌های امروز</span>
                  <strong>{analytics?.overview?.today_bookings ?? 0}</strong>
                  <small>رزروهای امروز</small>
                </div>
                <div className="bd-stat-card">
                  <div className="bd-stat-icon green"><Wallet /></div>
                  <span>درآمد پرداخت‌شده</span>
                  <strong className="bd-stat-money">{money(analytics?.overview?.paid_revenue ?? 0)}</strong>
                  <small>مجموع پرداخت‌های ثبت‌شده</small>
                </div>
                <div className="bd-stat-card">
                  <div className="bd-stat-icon orange"><TrendingUp /></div>
                  <span>نوبت‌های پیش‌رو</span>
                  <strong>{analytics?.overview?.upcoming_bookings ?? 0}</strong>
                  <small>رزروهای آینده</small>
                </div>
              </div>

              <div className="bd-section-grid">
                <section className="bd-panel">
                  <div className="bd-panel-heading"><h3>وضعیت نوبت‌ها</h3></div>
                  <div className="bd-status-list">
                    {(Array.isArray(analytics?.booking_statuses) ? analytics.booking_statuses : []).map((s: Item) => (
                      <div className="bd-status-row" key={s.status}>
                        <span>{s.status === "pending" ? "در انتظار" : s.status === "confirmed" ? "تأییدشده" : s.status === "cancelled" ? "لغوشده" : s.status === "completed" ? "تکمیل‌شده" : s.status}</span>
                        <strong>{s.count}</strong>
                      </div>
                    ))}
                    {!analytics?.booking_statuses?.length && <p className="bd-empty">هنوز اطلاعاتی ثبت نشده است.</p>}
                  </div>
                </section>

                <section className="bd-panel">
                  <div className="bd-panel-heading"><h3>خدمات محبوب</h3></div>
                  {(Array.isArray(analytics?.popular_services) ? analytics.popular_services : []).map((s: Item, i: number) => (
                    <div className="bd-popular-row" key={s.service_id ?? i}>
                      <span className="bd-rank">{i + 1}</span>
                      <div><strong>{s.service_name ?? s.name}</strong><small>{s.booking_count} نوبت</small></div>
                    </div>
                  ))}
                  {!analytics?.popular_services?.length && <p className="bd-empty">هنوز خدمتی رزرو نشده است.</p>}
                </section>
              </div>

              <section className="bd-panel bd-wide-panel">
                <div className="bd-panel-heading">
                  <h3>آخرین نوبت‌ها</h3>
                  <button className="bd-text-button" onClick={() => setTab("bookings")}>مشاهده همه</button>
                </div>
                <BookingTable items={bookings.slice(0, 5)} onStatus={changeBookingStatus} />
              </section>
            </>
          )}

          {tab === "bookings" && (
            <>
              {pageHeader("مشاهده و مدیریت رزروهای مشتریان")}
              <section className="bd-panel bd-wide-panel">
                <div className="bd-panel-heading"><h3>فهرست نوبت‌ها</h3></div>
                <BookingTable items={bookings} onStatus={changeBookingStatus} />
              </section>
            </>
          )}

          {tab === "branches" && (
            <>
              {pageHeader("شعبه‌ها و آدرس محل فعالیت")}
              <div className="bd-toolbar">
                <span>{branches.length} شعبه ثبت‌شده</span>
                <button className="bd-primary" onClick={() => openForm("branch")}><Plus size={18} /> افزودن شعبه</button>
              </div>
              <div className="bd-card-grid">
                {branches.map(b => (
                  <article className="bd-entity-card" key={b.id}>
                    <div className="bd-entity-icon"><MapPin /></div>
                    <h3>{b.name}</h3>
                    <p>{b.city}</p>
                    <p className="bd-address">{b.address}</p>
                    <p>{b.phone || "بدون شماره تماس"}</p>
                    <div className="bd-card-actions">
                      <button onClick={() => openForm("branch", b)}><Pencil size={16} /> ویرایش</button>
                      <button className="danger" onClick={() => removeItem("branches", b.id)}><Trash2 size={16} /> حذف</button>
                    </div>
                  </article>
                ))}
                {!branches.length && <EmptyState text="هنوز شعبه‌ای ثبت نکرده‌ای." />}
              </div>
            </>
          )}

          {tab === "services" && (
            <>
              {pageHeader("تعریف خدمات، قیمت و مدت زمان هر نوبت")}
              <div className="bd-toolbar">
                <span>{services.length} خدمت ثبت‌شده</span>
                <button className="bd-primary" onClick={() => openForm("service")}><Plus size={18} /> افزودن خدمت</button>
              </div>
              <div className="bd-table-wrap">
                <table className="bd-table">
                  <thead><tr><th>نام خدمت</th><th>مدت</th><th>قیمت</th><th>وضعیت</th><th>عملیات</th></tr></thead>
                  <tbody>
                    {services.map(s => (
                      <tr key={s.id}>
                        <td><strong>{s.name}</strong><small>{s.description}</small></td>
                        <td>{s.duration_minutes} دقیقه</td>
                        <td>{money(s.price_amount, s.currency)}</td>
                        <td><span className={`bd-pill ${s.is_active === false ? "inactive" : "active"}`}>{s.is_active === false ? "غیرفعال" : "فعال"}</span></td>
                        <td><div className="bd-row-actions">
                          <button onClick={() => openForm("service", s)}><Pencil size={16} /></button>
                          <button className="danger" onClick={() => removeItem("services", s.id)}><Trash2 size={16} /></button>
                        </div></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!services.length && <EmptyState text="هنوز خدمتی ثبت نشده است." />}
              </div>
            </>
          )}

          {tab === "employees" && (
            <>
              {pageHeader("مدیریت کارکنان و ارائه‌دهندگان خدمات")}
              <div className="bd-toolbar">
                <span>{employees.length} کارمند ثبت‌شده</span>
                <button className="bd-primary" onClick={() => openForm("employee")}><Plus size={18} /> افزودن کارمند</button>
              </div>
              <div className="bd-card-grid">
                {employees.map((employee) => (
                  <article className="bd-entity-card" key={employee.id}>
                    <div className="bd-employee-avatar">{(employee.full_name || "؟").charAt(0)}</div>
                    <h3>{employee.full_name}</h3>
                    <p>{employee.job_title || "عنوان شغلی ثبت نشده"}</p>
                    <p>{employee.phone || "شماره تماس ثبت نشده"}</p>
                    <div className="bd-card-actions">
                      <button onClick={() => openForm("employee", employee)}><Pencil size={16} /> ویرایش</button>
                      <button className="danger" onClick={() => removeItem("employees", employee.id)}><Trash2 size={16} /> حذف</button>
                    </div>
                  </article>
                ))}
                {!employees.length && <EmptyState text="هنوز کارمندی ثبت نشده است." />}
              </div>
            </>
          )}

          {tab === "hours" && (
            <>
              {pageHeader("تنظیم برنامه کاری شعبه‌ها")}
              <section className="bd-panel">
                <div className="bd-form">
                  <label>شعبه موردنظر</label>
                  <select value={selectedBranch} onChange={e => setSelectedBranch(e.target.value)}>
                    <option value="">انتخاب شعبه</option>
                    {branches.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}
                  </select>
                  <div className="bd-working-hours">
                    {weekdays.map((day, i) => {
                      const found = hours.find(h => Number(h.weekday) === i);
                      return (
                        <div className="bd-working-row" key={day}>
                          <strong>{day}</strong>
                          <input type="time" value={found?.start_time ?? "09:00"}
                            onChange={e => setHours(old => {
                              const next = [...old];
                              const index = next.findIndex(h => Number(h.weekday) === i);
                              if (index >= 0) next[index] = { ...next[index], start_time: e.target.value };
                              else next.push({ weekday: i, start_time: e.target.value, end_time: "21:00" });
                              return next;
                            })} />
                          <span>تا</span>
                          <input type="time" value={found?.end_time ?? "21:00"}
                            onChange={e => setHours(old => {
                              const next = [...old];
                              const index = next.findIndex(h => Number(h.weekday) === i);
                              if (index >= 0) next[index] = { ...next[index], end_time: e.target.value };
                              else next.push({ weekday: i, start_time: "09:00", end_time: e.target.value });
                              return next;
                            })} />
                        </div>
                      );
                    })}
                  </div>
                  <button className="bd-primary" onClick={saveWorkingHours} disabled={loading || !selectedBranch}>
                    <Check size={18} /> ذخیره ساعات کاری
                  </button>
                </div>
              </section>
            </>
          )}

          {tab === "settings" && (
            <>
              {pageHeader("ویرایش مشخصات و راه‌های ارتباطی مجموعه")}
              <section className="bd-panel bd-settings-panel">
                <form className="bd-form" onSubmit={saveBusiness}>
                  <label>نام کسب‌وکار *</label>
                  <input required value={businessForm.name}
                    onChange={e => setBusinessForm({ ...businessForm, name: e.target.value })} />
                  <label>درباره کسب‌وکار</label>
                  <textarea rows={5} value={businessForm.description}
                    onChange={e => setBusinessForm({ ...businessForm, description: e.target.value })} />
                  <label>شماره تماس</label>
                  <input value={businessForm.contact_phone}
                    onChange={e => setBusinessForm({ ...businessForm, contact_phone: e.target.value })} />
                  <label>ایمیل</label>
                  <input type="email" value={businessForm.contact_email}
                    onChange={e => setBusinessForm({ ...businessForm, contact_email: e.target.value })} />
                  <label>وب‌سایت</label>
                  <input value={businessForm.website}
                    onChange={e => setBusinessForm({ ...businessForm, website: e.target.value })} />
                  <button className="bd-primary" disabled={loading}><Check size={18} /> ذخیره تغییرات</button>
                </form>
              </section>
            </>
          )}
        </div>
      </main>

      {modalForm()}
    </div>
  );
}

function BookingTable({
  items,
  onStatus
}: {
  items: Item[];
  onStatus: (id: string, status: string) => void;
}) {
  if (!items.length) return <EmptyState text="هنوز نوبتی ثبت نشده است." />;

  return (
    <div className="bd-table-wrap">
      <table className="bd-table">
        <thead>
          <tr><th>کد رزرو</th><th>مشتری</th><th>خدمت</th><th>زمان</th><th>مبلغ</th><th>وضعیت</th><th>عملیات</th></tr>
        </thead>
        <tbody>
          {items.map(item => (
            <tr key={item.id}>
              <td>#{item.booking_code ?? item.id?.slice(0, 8)}</td>
              <td><strong>{item.customer_name}</strong><small>{item.customer_phone}</small></td>
              <td>{item.service_name ?? "—"}</td>
              <td>{item.starts_at ? new Date(item.starts_at).toLocaleString("fa-IR") : "—"}</td>
              <td>{money(item.total_amount ?? item.price_amount, item.currency)}</td>
              <td>
                <span className={`bd-pill ${item.status}`}>
                  {item.status === "pending" ? "در انتظار" :
                   item.status === "confirmed" ? "تأییدشده" :
                   item.status === "cancelled" ? "لغوشده" :
                   item.status === "completed" ? "تکمیل‌شده" : item.status}
                </span>
              </td>
              <td>
                <div className="bd-row-actions">
                  {item.status === "pending" && <>
                    <button title="تأیید" onClick={() => onStatus(item.id, "confirmed")}><Check size={16} /></button>
                    <button className="danger" title="لغو" onClick={() => onStatus(item.id, "cancelled")}><X size={16} /></button>
                  </>}
                  {item.status === "confirmed" &&
                    <button title="تکمیل" onClick={() => onStatus(item.id, "completed")}><Check size={16} /></button>}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return <div className="bd-empty-state"><CalendarDays size={30} /><p>{text}</p></div>;
}


