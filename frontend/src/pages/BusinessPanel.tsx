
import { useEffect, useState } from "react";
import {
  LayoutDashboard, CalendarDays, Store, BriefcaseBusiness,
  Users, Clock, CreditCard, Bell, LogOut, Plus, Trash2,
  RefreshCw, Check, X, Menu
} from "lucide-react";
import { businessApi } from "../api/business";
import { logout } from "../api/client";
import "./BusinessPanel.css";

type Tab =
  | "dashboard" | "bookings" | "branches" | "services"
  | "employees" | "hours" | "payments" | "notifications";

const menu: { id: Tab; title: string; icon: any }[] = [
  { id: "dashboard", title: "داشبورد", icon: LayoutDashboard },
  { id: "bookings", title: "رزروها", icon: CalendarDays },
  { id: "branches", title: "شعبه‌ها", icon: Store },
  { id: "services", title: "خدمات", icon: BriefcaseBusiness },
  { id: "employees", title: "کارمندان", icon: Users },
  { id: "hours", title: "ساعات کاری", icon: Clock },
  { id: "payments", title: "پرداخت‌ها", icon: CreditCard },
  { id: "notifications", title: "اعلان‌ها", icon: Bell },
];

const asArray = (value: any): any[] => {
  if (Array.isArray(value)) return value;
  if (Array.isArray(value?.items)) return value.items;
  if (Array.isArray(value?.results)) return value.results;
  if (Array.isArray(value?.data)) return value.data;
  return [];
};

const getId = (item: any) => String(item.id ?? item.uuid ?? "");
const money = (value: any) =>
  Number(value || 0).toLocaleString("fa-IR") + " تومان";

export default function BusinessPanel() {
  const [tab, setTab] = useState<Tab>("dashboard");
  const [data, setData] = useState<any>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const [mobileMenu, setMobileMenu] = useState(false);

  const loaders: Record<Tab, () => Promise<any>> = {
    dashboard: async () => {
      const [summary, analytics, upcoming] = await Promise.all([
        businessApi.summary(),
        businessApi.analytics(),
        businessApi.upcoming(),
      ]);
      return { summary, analytics, upcoming: asArray(upcoming) };
    },
    bookings: async () => ({ bookings: asArray(await businessApi.bookings()) }),
    branches: async () => ({ branches: asArray(await businessApi.branches()) }),
    services: async () => ({ services: asArray(await businessApi.services()) }),
    employees: async () => ({ employees: asArray(await businessApi.employees()) }),
    hours: async () => ({
      branches: asArray(await businessApi.branches()),
      employees: asArray(await businessApi.employees()),
      timeOff: asArray(await businessApi.timeOff()),
    }),
    payments: async () => ({ payments: asArray(await businessApi.payments()) }),
    notifications: async () => ({
      notifications: asArray(await businessApi.notifications()),
    }),
  };

  async function load() {
    setLoading(true);
    setError("");
    try {
      setData(await loaders[tab]());
    } catch (e: any) {
      setError(e.message || "دریافت اطلاعات ناموفق بود.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [tab]);

  function changeTab(id: Tab) {
    setTab(id);
    setFormOpen(false);
    setMobileMenu(false);
  }

  async function perform(action: () => Promise<any>, message: string) {
    try {
      await action();
      setNotice(message);
      setFormOpen(false);
      setForm({});
      await load();
    } catch (e: any) {
      setError(e.message || "عملیات انجام نشد.");
    }
  }

  async function submitForm(event: React.FormEvent) {
    event.preventDefault();
    const f = form;

    if (tab === "branches") {
      await perform(() => businessApi.createBranch({
        name: f.name,
        address: f.address,
        city: f.city,
        country_code: f.country_code || "IR",
        phone: f.phone || null,
      }), "شعبه اضافه شد.");
    }

    if (tab === "services") {
      await perform(() => businessApi.createService({
        name: f.name,
        description: f.description || "",
        duration_minutes: Number(f.duration_minutes),
        price_amount: Number(f.price_amount),
        currency: "IRR",
      }), "خدمت اضافه شد.");
    }

    if (tab === "employees") {
      await perform(() => businessApi.createEmployee({
        full_name: f.full_name,
        phone: f.phone,
        job_title: f.job_title || "",
      }), "کارمند اضافه شد.");
    }

    if (tab === "hours") {
      const payload = {
        weekday: Number(f.weekday),
        start_time: f.start_time,
        end_time: f.end_time,
      };
      if (f.branch_id) {
        await perform(
          () => businessApi.saveWorkingHours(f.branch_id, payload),
          "ساعات کاری ذخیره شد."
        );
      } else if (f.employee_id) {
        await perform(
          () => businessApi.saveEmployeeHours(f.employee_id, {
            ...payload,
            branch_id: f.employee_branch_id || null,
          }),
          "ساعات کاری کارمند ذخیره شد."
        );
      }
    }
  }

  async function removeItem(kind: "branches" | "services" | "employees", id: string) {
    if (!window.confirm("از حذف این مورد مطمئنی؟")) return;
    const actions = {
      branches: businessApi.deleteBranch,
      services: businessApi.deleteService,
      employees: businessApi.deleteEmployee,
    };
    await perform(() => actions[kind](id), "مورد حذف شد.");
  }

  async function updateBooking(id: string, status: string) {
    await perform(
      () => businessApi.updateBooking(id, status),
      "وضعیت رزرو تغییر کرد."
    );
  }

  async function markRead(id: string) {
    await perform(
      () => businessApi.readNotification(id),
      "اعلان خوانده شد."
    );
  }

  const title = menu.find((item) => item.id === tab)?.title;

  function openCreateForm() {
    setForm({});
    setFormOpen(true);
    setError("");
  }

  function field(name: string, label: string, type = "text", required = true) {
    return (
      <label className="bp-field" key={name}>
        <span>{label}</span>
        <input
          type={type}
          required={required}
          value={form[name] || ""}
          onChange={(e) =>
            setForm((old) => ({ ...old, [name]: e.target.value }))
          }
        />
      </label>
    );
  }

  function selectField(name: string, label: string, options: [string, string][]) {
    return (
      <label className="bp-field" key={name}>
        <span>{label}</span>
        <select
          required
          value={form[name] || ""}
          onChange={(e) =>
            setForm((old) => ({ ...old, [name]: e.target.value }))
          }
        >
          <option value="">انتخاب کنید</option>
          {options.map(([value, text]) => (
            <option value={value} key={value}>{text}</option>
          ))}
        </select>
      </label>
    );
  }

  function renderForm() {
    if (tab === "branches") return (
      <>
        {field("name", "نام شعبه")}
        {field("city", "شهر")}
        {field("address", "آدرس")}
        {field("phone", "شماره تماس", "tel", false)}
        {field("country_code", "کد کشور (مثلاً IR)", "text", false)}
      </>
    );

    if (tab === "services") return (
      <>
        {field("name", "نام خدمت")}
        {field("description", "توضیحات", "text", false)}
        {field("duration_minutes", "مدت زمان (دقیقه)", "number")}
        {field("price_amount", "قیمت (ریال)", "number")}
      </>
    );

    if (tab === "employees") return (
      <>
        {field("full_name", "نام و نام خانوادگی")}
        {field("phone", "شماره موبایل", "tel")}
        {field("job_title", "عنوان شغلی", "text", false)}
      </>
    );

    if (tab === "hours") return (
      <>
        {selectField("branch_id", "شعبه", (data.branches || []).map((b: any) => [getId(b), b.name]))}
        {selectField("employee_id", "کارمند (اختیاری)", [
          ["", "بدون انتخاب کارمند"],
          ...(data.employees || []).map((e: any) => [getId(e), e.full_name]),
        ])}
        {selectField("weekday", "روز هفته", [
          ["0", "دوشنبه"], ["1", "سه‌شنبه"], ["2", "چهارشنبه"],
          ["3", "پنج‌شنبه"], ["4", "جمعه"], ["5", "شنبه"], ["6", "یکشنبه"],
        ])}
        {field("start_time", "ساعت شروع", "time")}
        {field("end_time", "ساعت پایان", "time")}
      </>
    );

    return null;
  }

  function renderDashboard() {
    const s = data.summary || {};
    const stats = [
      ["تعداد رزروها", s.total_bookings ?? s.bookings_count ?? 0],
      ["رزروهای امروز", s.today_bookings ?? 0],
      ["درآمد", money(s.total_revenue ?? s.revenue ?? 0)],
      ["رزروهای در انتظار", s.pending_bookings ?? 0],
    ];

    return (
      <>
        <div className="bp-stats">
          {stats.map(([label, value]) => (
            <div className="bp-stat" key={String(label)}>
              <span>{label}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
        <section className="bp-card">
          <h3>رزروهای پیش‌رو</h3>
          <BookingTable items={data.upcoming || []} onStatus={updateBooking} />
        </section>
      </>
    );
  }

  function renderContent() {
    if (tab === "dashboard") return renderDashboard();

    if (tab === "bookings") return (
      <section className="bp-card">
        <BookingTable items={data.bookings || []} onStatus={updateBooking} />
      </section>
    );

    if (tab === "branches" || tab === "services" || tab === "employees") {
      const key = tab;
      const items = data[key] || [];
      const names: Record<string, string[]> = {
        branches: ["name", "city", "address"],
        services: ["name", "duration_minutes", "price_amount"],
        employees: ["full_name", "phone", "job_title"],
      };
      return (
        <div className="bp-list">
          {items.map((item: any) => (
            <article className="bp-item" key={getId(item)}>
              <div>
                <strong>{item[names[key][0]]}</strong>
                <span>{item[names[key][1]]}</span>
                <small>{key === "services" ? money(item.price_amount) : item[names[key][2]]}</small>
              </div>
              <button className="bp-icon-btn danger" onClick={() => void removeItem(key, getId(item))}>
                <Trash2 size={17} />
              </button>
            </article>
          ))}
          {!items.length && <Empty text="هنوز موردی ثبت نشده است." />}
        </div>
      );
    }

    if (tab === "hours") return (
      <div className="bp-two-col">
        <section className="bp-card">
          <h3>ثبت ساعات کاری</h3>
          <p>برای ثبت ساعت کاری شعبه، شعبه را انتخاب کنید. برای کارمند، شناسه کارمند را نیز انتخاب کنید.</p>
          <button className="bp-primary" onClick={openCreateForm}><Plus size={16} /> افزودن ساعت کاری</button>
        </section>
        <section className="bp-card">
          <h3>مرخصی‌ها</h3>
          {(data.timeOff || []).map((item: any) => (
            <div className="bp-item" key={getId(item)}>
              <div>
                <strong>{item.reason || "مرخصی"}</strong>
                <span>{item.starts_at} تا {item.ends_at}</span>
              </div>
              <button className="bp-icon-btn danger" onClick={() => void perform(
                () => businessApi.deleteTimeOff(getId(item)), "مرخصی حذف شد."
              )}><Trash2 size={16} /></button>
            </div>
          ))}
          {!data.timeOff?.length && <Empty text="مرخصی ثبت‌شده‌ای وجود ندارد." />}
        </section>
      </div>
    );

    if (tab === "payments") return (
      <section className="bp-card">
        <h3>تاریخچه پرداخت‌ها</h3>
        <div className="bp-table-wrap">
          <table>
            <thead><tr><th>شناسه</th><th>مبلغ</th><th>وضعیت</th><th>تاریخ</th></tr></thead>
            <tbody>
              {(data.payments || []).map((p: any) => (
                <tr key={getId(p)}>
                  <td>{getId(p).slice(0, 8)}</td>
                  <td>{money(p.amount)}</td>
                  <td><span className="bp-status">{p.status}</span></td>
                  <td>{p.created_at ? new Date(p.created_at).toLocaleDateString("fa-IR") : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!data.payments?.length && <Empty text="پرداختی ثبت نشده است." />}
      </section>
    );

    if (tab === "notifications") return (
      <section className="bp-card">
        <div className="bp-section-head">
          <h3>اعلان‌ها</h3>
          <button className="bp-secondary" onClick={() => void perform(
            () => businessApi.readAllNotifications(), "همه اعلان‌ها خوانده شدند."
          )}>خواندن همه</button>
        </div>
        {(data.notifications || []).map((n: any) => (
          <article className={`bp-notice ${n.is_read ? "read" : ""}`} key={getId(n)}>
            <div>
              <strong>{n.title}</strong>
              <p>{n.message}</p>
              <small>{n.created_at ? new Date(n.created_at).toLocaleString("fa-IR") : ""}</small>
            </div>
            {!n.is_read && <button className="bp-secondary" onClick={() => void markRead(getId(n))}>خواندم</button>}
          </article>
        ))}
        {!data.notifications?.length && <Empty text="اعلانی وجود ندارد." />}
      </section>
    );
  }

  return (
    <div className="bp-shell" dir="rtl">
      <aside className={`bp-sidebar ${mobileMenu ? "open" : ""}`}>
        <div className="bp-brand"><span>Bookly</span><small>پنل مدیریت کسب‌وکار</small></div>
        <nav>
          {menu.map(({ id, title: label, icon: Icon }) => (
            <button className={tab === id ? "active" : ""} key={id} onClick={() => changeTab(id)}>
              <Icon size={19} /> {label}
            </button>
          ))}
        </nav>
        <button className="bp-logout" onClick={logout}><LogOut size={18} /> خروج از حساب</button>
      </aside>

      <main className="bp-main">
        <header className="bp-topbar">
          <button className="bp-mobile-menu" onClick={() => setMobileMenu(!mobileMenu)}><Menu /></button>
          <div><span className="bp-muted">مدیریت کسب‌وکار</span><h1>{title}</h1></div>
          <button className="bp-refresh" onClick={() => void load()} disabled={loading}>
            <RefreshCw size={17} /> بروزرسانی
          </button>
        </header>

        {notice && <div className="bp-success"><Check size={17} />{notice}<button onClick={() => setNotice("")}><X size={15} /></button></div>}
        {error && <div className="bp-error">{error}</div>}

        {tab !== "dashboard" && ["branches", "services", "employees", "hours"].includes(tab) && (
          <div className="bp-actions">
            {tab !== "hours" && <button className="bp-primary" onClick={openCreateForm}><Plus size={17} /> افزودن</button>}
          </div>
        )}

        {formOpen && (
          <form className="bp-form bp-card" onSubmit={submitForm}>
            <div className="bp-section-head"><h3>ثبت اطلاعات جدید</h3><button type="button" className="bp-icon-btn" onClick={() => setFormOpen(false)}><X /></button></div>
            <div className="bp-form-grid">{renderForm()}</div>
            <button className="bp-primary" type="submit">ذخیره اطلاعات</button>
          </form>
        )}

        {loading ? <div className="bp-loading">در حال دریافت اطلاعات...</div> : renderContent()}
      </main>
    </div>
  );
}

function Empty({ text }: { text: string }) {
  return <div className="bp-empty">{text}</div>;
}

function BookingTable({
  items,
  onStatus,
}: {
  items: any[];
  onStatus: (id: string, status: string) => void;
}) {
  if (!items.length) return <Empty text="رزروی برای نمایش وجود ندارد." />;

  return (
    <div className="bp-table-wrap">
      <table>
        <thead>
          <tr><th>کد رزرو</th><th>مشتری</th><th>تلفن</th><th>وضعیت</th><th>عملیات</th></tr>
        </thead>
        <tbody>
          {items.map((b) => (
            <tr key={getId(b)}>
              <td>{b.booking_code || getId(b).slice(0, 8)}</td>
              <td>{b.customer_name || "—"}</td>
              <td>{b.customer_phone || "—"}</td>
              <td><span className="bp-status">{b.status}</span></td>
              <td className="bp-row-actions">
                {b.status === "pending" && (
                  <button title="تأیید" onClick={() => onStatus(getId(b), "confirmed")}><Check size={16} /></button>
                )}
                {["pending", "confirmed"].includes(b.status) && (
                  <button title="لغو" onClick={() => onStatus(getId(b), "cancelled")}><X size={16} /></button>
                )}
                {b.status === "confirmed" && (
                  <button title="تکمیل" onClick={() => onStatus(getId(b), "completed")}><Check size={16} /></button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
