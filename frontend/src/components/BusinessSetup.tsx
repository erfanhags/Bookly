
import { API_BASE } from "../config";
import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight, ArrowLeft, Building2, MapPin, Phone, Globe, Mail,
  CheckCircle2, LoaderCircle, Plus, Trash2, Users, Clock,
  Scissors, LogOut, Save
} from "lucide-react";
import "./BusinessSetup.css";

type Props = {
  onComplete: () => void;
  onLogout: () => void;
};

type Branch = {
  id?: string;
  name: string;
  address: string;
  city: string;
  country_code: string;
  latitude: number | null;
  longitude: number | null;
  timezone: string;
  phone: string;
};

type Service = {
  id?: string;
  name: string;
  description: string;
  duration_minutes: number;
  price_amount: number;
  currency: string;
};

type Employee = {
  id?: string;
  full_name: string;
  phone: string;
  job_title: string;
};

type WorkingHour = {
  weekday: number;
  start_time: string;
  end_time: string;
};

const API = API_BASE;

const weekdays = [
  "شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه",
  "چهارشنبه", "پنجشنبه", "جمعه"
];

const newBranch = (): Branch => ({
  name: "", address: "", city: "", country_code: "IR",
  latitude: null, longitude: null,
  timezone: "Asia/Tehran", phone: ""
});

const newService = (): Service => ({
  name: "", description: "", duration_minutes: 30,
  price_amount: 0, currency: "IRR"
});

const newEmployee = (): Employee => ({
  full_name: "", phone: "", job_title: ""
});

const defaultHours = (): WorkingHour[] =>
  weekdays.map((_, weekday) => ({
    weekday,
    start_time: weekday === 6 ? "09:00" : "09:00",
    end_time: weekday === 6 ? "14:00" : "21:00"
  }));

export default function BusinessSetup({ onComplete, onLogout }: Props) {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [profile, setProfile] = useState({
    name: "",
    description: "",
    contact_phone: "",
    contact_email: "",
    website: ""
  });

  const [branches, setBranches] = useState<Branch[]>([newBranch()]);
  const [services, setServices] = useState<Service[]>([newService()]);
  const [employees, setEmployees] = useState<Employee[]>([newEmployee()]);
  const [hours, setHours] = useState<WorkingHour[]>(defaultHours());

  const [savedBranches, setSavedBranches] = useState<Branch[]>([]);
  const [selectedBranch, setSelectedBranch] = useState("");

  const token = localStorage.getItem("bookly_access_token");

  async function request(
    path: string,
    method = "GET",
    body?: unknown
  ) {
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
          : "عملیات ناموفق بود. اطلاعات ارسالی و اتصال سرور را بررسی کن."
      );
    }

    return data;
  }

  function listFrom(data: any, key: string) {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.[key])) return data[key];
    return [];
  }

  useEffect(() => {
    async function load() {
      try {
        const [businessData, branchData, serviceData, employeeData] =
          await Promise.all([
            request("/business/me"),
            request("/business/branches"),
            request("/business/services"),
            request("/business/employees")
          ]);

        const business = businessData.business ?? businessData;

        setProfile({
          name: business.name ?? "",
          description: business.description ?? "",
          contact_phone: business.contact_phone ?? "",
          contact_email: business.contact_email ?? "",
          website: business.website ?? ""
        });

        const branchList = listFrom(branchData, "branches");
        if (branchList.length) {
          setSavedBranches(branchList);
          setBranches(branchList.map((item: any) => ({
            ...newBranch(),
            ...item
          })));
          setSelectedBranch(branchList[0].id);
        }

        const serviceList = listFrom(serviceData, "services");
        if (serviceList.length) {
          setServices(serviceList.map((item: any) => ({
            ...newService(),
            ...item
          })));
        }

        const employeeList = listFrom(employeeData, "employees");
        if (employeeList.length) {
          setEmployees(employeeList.map((item: any) => ({
            ...newEmployee(),
            ...item
          })));
        }
      } catch (e) {
        console.error("Setup loading:", e);
      }
    }

    load();
  }, []);

  function notifySuccess(message: string) {
    setError("");
    setSuccess(message);
  }

  async function saveProfile(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      await request("/business/me", "PATCH", {
        name: profile.name,
        description: profile.description || null,
        contact_phone: profile.contact_phone || null,
        contact_email: profile.contact_email || null,
        website: profile.website || null
      });

      notifySuccess("اطلاعات کسب‌وکار ذخیره شد.");
      setStep(2);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در ذخیره اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  async function saveBranches(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const valid = branches.filter(
        b => b.name.trim() && b.city.trim() && b.address.trim()
      );

      if (!valid.length) throw new Error("حداقل یک شعبه کامل ثبت کن.");

      const result: Branch[] = [];

      for (const b of valid) {
        const payload = {
          name: b.name,
          address: b.address,
          city: b.city,
          country_code: b.country_code,
          latitude: b.latitude,
          longitude: b.longitude,
          timezone: b.timezone,
          phone: b.phone || null
        };

        const data = b.id
          ? await request(`/business/branches/${b.id}`, "PATCH", payload)
          : await request("/business/branches", "POST", payload);

        result.push(data.branch ?? data);
      }

      const refreshed = await request("/business/branches");
      const items = listFrom(refreshed, "branches");

      setSavedBranches(items.length ? items : result);
      setSelectedBranch(
        items[0]?.id ?? result[0]?.id ?? selectedBranch
      );
      notifySuccess("شعبه‌ها ذخیره شدند.");
      setStep(3);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در ثبت شعبه");
    } finally {
      setLoading(false);
    }
  }

  async function saveServices(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const valid = services.filter(s => s.name.trim());

      if (!valid.length) {
        throw new Error("حداقل یک خدمت ثبت کن.");
      }

      for (const s of valid) {
        const payload = {
          name: s.name,
          description: s.description || null,
          duration_minutes: Number(s.duration_minutes),
          price_amount: Number(s.price_amount),
          currency: s.currency
        };

        if (s.id) {
          await request(`/business/services/${s.id}`, "PATCH", payload);
        } else {
          await request("/business/services", "POST", payload);
        }
      }

      const data = await request("/business/services");
      const items = listFrom(data, "services");
      setServices(items.length ? items.map((s: any) => ({
        ...newService(), ...s
      })) : services);

      notifySuccess("خدمات و قیمت‌ها ذخیره شدند.");
      setStep(4);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در ثبت خدمات");
    } finally {
      setLoading(false);
    }
  }

  async function saveEmployees(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const valid = employees.filter(x => x.full_name.trim());

      for (const employee of valid) {
        const payload = {
          full_name: employee.full_name,
          phone: employee.phone || null,
          job_title: employee.job_title || null
        };

        if (employee.id) {
          await request(`/business/employees/${employee.id}`, "PATCH", payload);
        } else {
          await request("/business/employees", "POST", payload);
        }
      }

      const data = await request("/business/employees");
      const items = listFrom(data, "employees");
      setEmployees(items.length ? items.map((x: any) => ({
        ...newEmployee(), ...x
      })) : employees);

      notifySuccess("اطلاعات کارکنان ذخیره شد.");
      setStep(5);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در ثبت کارکنان");
    } finally {
      setLoading(false);
    }
  }

  async function saveHours(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      if (!selectedBranch) {
        throw new Error("ابتدا یک شعبه انتخاب کن.");
      }

      const filled = hours.filter(h => h.start_time && h.end_time);

      for (const h of filled) {
        if (h.start_time >= h.end_time) {
          throw new Error(`ساعت پایان ${weekdays[h.weekday]} باید بعد از شروع باشد.`);
        }
      }

      // One atomic PUT that replaces all hours of the branch (re-saving no
      // longer creates duplicate rows).
      await request(
        `/business/branches/${selectedBranch}/working-hours`,
        "PUT",
        {
          hours: filled.map(h => ({
            weekday: h.weekday,
            start_time: h.start_time,
            end_time: h.end_time
          }))
        }
      );

      notifySuccess("ساعات کاری ثبت شد. راه‌اندازی کسب‌وکار تکمیل شد.");
      setTimeout(onComplete, 500);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در ثبت ساعات کاری");
    } finally {
      setLoading(false);
    }
  }

  function updateBranch(index: number, field: keyof Branch, value: any) {
    setBranches(old => old.map((b, i) =>
      i === index ? { ...b, [field]: value } : b
    ));
  }

  function updateService(index: number, field: keyof Service, value: any) {
    setServices(old => old.map((s, i) =>
      i === index ? { ...s, [field]: value } : s
    ));
  }

  function updateEmployee(index: number, field: keyof Employee, value: any) {
    setEmployees(old => old.map((x, i) =>
      i === index ? { ...x, [field]: value } : x
    ));
  }

  function updateHour(index: number, field: keyof WorkingHour, value: any) {
    setHours(old => old.map((h, i) =>
      i === index ? { ...h, [field]: value } : h
    ));
  }

  const steps = [
    "اطلاعات کسب‌وکار",
    "شعبه و موقعیت",
    "خدمات و قیمت‌ها",
    "کارکنان",
    "ساعات کاری"
  ];

  const icons = [Building2, MapPin, Scissors, Users, Clock];

  function goBack() {
    setError("");
    setSuccess("");
    setStep(s => Math.max(1, s - 1));
  }

  return (
    <div className="business-setup">
      <aside className="setup-sidebar">
        <div className="setup-brand">
          <Building2 size={30} />
          <span>Bookly</span>
        </div>

        <div className="setup-sidebar-content">
          <h2>راه‌اندازی کسب‌وکار</h2>
          <p>اطلاعات مجموعه‌ات رو تکمیل کن و وارد بوکلی شو.</p>

          <div className="setup-steps">
            {steps.map((label, index) => {
              const number = index + 1;
              const Icon = icons[index];

              return (
                <div
                  key={label}
                  className={`setup-step ${step === number ? "active" : ""} ${step > number ? "completed" : ""}`}
                >
                  <span className="setup-step-number">
                    {step > number ? <CheckCircle2 size={19} /> : <Icon size={18} />}
                  </span>
                  <span>{label}</span>
                </div>
              );
            })}
          </div>
        </div>

        <button className="setup-logout" onClick={onLogout}>
          <LogOut size={17} /> خروج از حساب
        </button>
      </aside>

      <main className="setup-main">
        <div className="setup-content">
          <div className="setup-progress">
            <span>مرحله {step} از ۵</span>
            <div className="setup-progress-track">
              <div style={{ width: `${step * 20}%` }} />
            </div>
          </div>

          {error && <div className="setup-error">{error}</div>}
          {success && <div className="setup-success">{success}</div>}

          {step === 1 && (
            <>
              <div className="setup-heading">
                <span className="setup-icon"><Building2 size={25} /></span>
                <h1>معرفی کسب‌وکار</h1>
                <p>اطلاعات اصلی مجموعه‌ات رو وارد کن.</p>
              </div>

              <form className="setup-form" onSubmit={saveProfile}>
                <label>نام کسب‌وکار *</label>
                <div className="setup-input">
                  <Building2 size={18} />
                  <input required value={profile.name}
                    onChange={e => setProfile({ ...profile, name: e.target.value })}
                    placeholder="مثلاً سالن زیبایی الیزه" />
                </div>

                <label>شماره تماس</label>
                <div className="setup-input">
                  <Phone size={18} />
                  <input value={profile.contact_phone}
                    onChange={e => setProfile({ ...profile, contact_phone: e.target.value })}
                    placeholder="شماره تماس مجموعه" />
                </div>

                <label>ایمیل</label>
                <div className="setup-input">
                  <Mail size={18} />
                  <input type="email" value={profile.contact_email}
                    onChange={e => setProfile({ ...profile, contact_email: e.target.value })}
                    placeholder="example@email.com" />
                </div>

                <label>وب‌سایت</label>
                <div className="setup-input">
                  <Globe size={18} />
                  <input value={profile.website}
                    onChange={e => setProfile({ ...profile, website: e.target.value })}
                    placeholder="https://example.com" />
                </div>

                <label>درباره کسب‌وکار</label>
                <textarea rows={4} value={profile.description}
                  onChange={e => setProfile({ ...profile, description: e.target.value })}
                  placeholder="توضیحی درباره مجموعه و خدمات..." />

                <button className="setup-primary" disabled={loading}>
                  {loading ? <LoaderCircle className="spin" /> : "ذخیره و ادامه"}
                  {!loading && <ArrowLeft size={18} />}
                </button>
              </form>
            </>
          )}

          {step === 2 && (
            <>
              <div className="setup-heading">
                <span className="setup-icon"><MapPin size={25} /></span>
                <h1>شعبه‌ها و موقعیت مکانی</h1>
                <p>محل فعالیت مجموعه رو ثبت کن.</p>
              </div>

              <form className="setup-form" onSubmit={saveBranches}>
                {branches.map((b, i) => (
                  <section className="branch-card" key={b.id ?? i}>
                    <div className="branch-card-header">
                      <h3>شعبه {i + 1}</h3>
                      {branches.length > 1 && (
                        <button type="button" className="branch-remove"
                          onClick={() => setBranches(old => old.filter((_, n) => n !== i))}>
                          <Trash2 size={17} /> حذف
                        </button>
                      )}
                    </div>

                    <label>نام شعبه *</label>
                    <div className="setup-input">
                      <Building2 size={18} />
                      <input required value={b.name}
                        onChange={e => updateBranch(i, "name", e.target.value)}
                        placeholder="شعبه مرکزی" />
                    </div>

                    <label>شهر *</label>
                    <div className="setup-input">
                      <MapPin size={18} />
                      <input required value={b.city}
                        onChange={e => updateBranch(i, "city", e.target.value)}
                        placeholder="تهران" />
                    </div>

                    <label>آدرس کامل *</label>
                    <textarea required rows={3} value={b.address}
                      onChange={e => updateBranch(i, "address", e.target.value)}
                      placeholder="خیابان، کوچه، پلاک..." />

                    <label>شماره تماس شعبه</label>
                    <div className="setup-input">
                      <Phone size={18} />
                      <input value={b.phone}
                        onChange={e => updateBranch(i, "phone", e.target.value)}
                        placeholder="شماره تماس" />
                    </div>

                    <div className="branch-coordinate-grid">
                      <div>
                        <label>عرض جغرافیایی</label>
                        <input type="number" step="any" value={b.latitude ?? ""}
                          onChange={e => updateBranch(i, "latitude", e.target.value === "" ? null : Number(e.target.value))} />
                      </div>
                      <div>
                        <label>طول جغرافیایی</label>
                        <input type="number" step="any" value={b.longitude ?? ""}
                          onChange={e => updateBranch(i, "longitude", e.target.value === "" ? null : Number(e.target.value))} />
                      </div>
                    </div>

                    <label>منطقه زمانی</label>
                    <select value={b.timezone}
                      onChange={e => updateBranch(i, "timezone", e.target.value)}>
                      <option value="Asia/Tehran">تهران</option>
                      <option value="Europe/Berlin">برلین</option>
                      <option value="UTC">UTC</option>
                    </select>
                  </section>
                ))}

                <button type="button" className="setup-secondary"
                  onClick={() => setBranches(old => [...old, newBranch()])}>
                  <Plus size={18} /> افزودن شعبه
                </button>

                <div className="setup-actions">
                  <button type="button" className="setup-back" onClick={goBack}>
                    <ArrowRight size={18} /> قبلی
                  </button>
                  <button className="setup-primary" disabled={loading}>
                    {loading ? <LoaderCircle className="spin" /> : "ذخیره و ادامه"}
                    {!loading && <ArrowLeft size={18} />}
                  </button>
                </div>
              </form>
            </>
          )}

          {step === 3 && (
            <>
              <div className="setup-heading">
                <span className="setup-icon"><Scissors size={25} /></span>
                <h1>خدمات و قیمت‌ها</h1>
                <p>خدماتی که مشتری می‌تواند رزرو کند را وارد کن.</p>
              </div>

              <form className="setup-form" onSubmit={saveServices}>
                {services.map((s, i) => (
                  <section className="branch-card" key={s.id ?? i}>
                    <div className="branch-card-header">
                      <h3>خدمت {i + 1}</h3>
                      {services.length > 1 && (
                        <button type="button" className="branch-remove"
                          onClick={() => setServices(old => old.filter((_, n) => n !== i))}>
                          <Trash2 size={17} /> حذف
                        </button>
                      )}
                    </div>

                    <label>نام خدمت *</label>
                    <input required value={s.name}
                      onChange={e => updateService(i, "name", e.target.value)}
                      placeholder="مثلاً اصلاح مو" />

                    <label>توضیحات</label>
                    <textarea rows={2} value={s.description}
                      onChange={e => updateService(i, "description", e.target.value)}
                      placeholder="توضیحات خدمت..." />

                    <div className="branch-coordinate-grid">
                      <div>
                        <label>مدت انجام (دقیقه)</label>
                        <input type="number" min="5" required
                          value={s.duration_minutes}
                          onChange={e => updateService(i, "duration_minutes", Number(e.target.value))} />
                      </div>
                      <div>
                        <label>قیمت</label>
                        <input type="number" min="0" required
                          value={s.price_amount}
                          onChange={e => updateService(i, "price_amount", Number(e.target.value))} />
                      </div>
                    </div>

                    <label>واحد پول</label>
                    <select value={s.currency}
                      onChange={e => updateService(i, "currency", e.target.value)}>
                      <option value="IRR">ریال</option>
                      <option value="USD">دلار</option>
                      <option value="EUR">یورو</option>
                    </select>
                  </section>
                ))}

                <button type="button" className="setup-secondary"
                  onClick={() => setServices(old => [...old, newService()])}>
                  <Plus size={18} /> افزودن خدمت جدید
                </button>

                <div className="setup-actions">
                  <button type="button" className="setup-back" onClick={goBack}>
                    <ArrowRight size={18} /> قبلی
                  </button>
                  <button className="setup-primary" disabled={loading}>
                    {loading ? <LoaderCircle className="spin" /> : "ذخیره خدمات و ادامه"}
                    {!loading && <ArrowLeft size={18} />}
                  </button>
                </div>
              </form>
            </>
          )}

          {step === 4 && (
            <>
              <div className="setup-heading">
                <span className="setup-icon"><Users size={25} /></span>
                <h1>معرفی کارکنان</h1>
                <p>افرادی که خدمات را ارائه می‌کنند ثبت کن.</p>
              </div>

              <form className="setup-form" onSubmit={saveEmployees}>
                {employees.map((employee, i) => (
                  <section className="branch-card" key={employee.id ?? i}>
                    <div className="branch-card-header">
                      <h3>کارمند {i + 1}</h3>
                      {employees.length > 1 && (
                        <button type="button" className="branch-remove"
                          onClick={() => setEmployees(old => old.filter((_, n) => n !== i))}>
                          <Trash2 size={17} /> حذف
                        </button>
                      )}
                    </div>

                    <label>نام و نام خانوادگی *</label>
                    <input required value={employee.full_name}
                      onChange={e => updateEmployee(i, "full_name", e.target.value)}
                      placeholder="نام کارمند" />

                    <label>شماره تماس</label>
                    <div className="setup-input">
                      <Phone size={18} />
                      <input value={employee.phone}
                        onChange={e => updateEmployee(i, "phone", e.target.value)}
                        placeholder="شماره تماس" />
                    </div>

                    <label>عنوان شغلی</label>
                    <input value={employee.job_title}
                      onChange={e => updateEmployee(i, "job_title", e.target.value)}
                      placeholder="مثلاً آرایشگر، پزشک، مربی..." />
                  </section>
                ))}

                <button type="button" className="setup-secondary"
                  onClick={() => setEmployees(old => [...old, newEmployee()])}>
                  <Plus size={18} /> افزودن کارمند
                </button>

                <div className="setup-actions">
                  <button type="button" className="setup-back" onClick={goBack}>
                    <ArrowRight size={18} /> قبلی
                  </button>
                  <button className="setup-primary" disabled={loading}>
                    {loading ? <LoaderCircle className="spin" /> : "ذخیره کارکنان و ادامه"}
                    {!loading && <ArrowLeft size={18} />}
                  </button>
                </div>
              </form>
            </>
          )}

          {step === 5 && (
            <>
              <div className="setup-heading">
                <span className="setup-icon"><Clock size={25} /></span>
                <h1>ساعات کاری مجموعه</h1>
                <p>ساعت شروع و پایان فعالیت هر روز را مشخص کن.</p>
              </div>

              <form className="setup-form" onSubmit={saveHours}>
                <label>انتخاب شعبه</label>
                <select required value={selectedBranch}
                  onChange={e => setSelectedBranch(e.target.value)}>
                  <option value="">انتخاب شعبه</option>
                  {savedBranches.map((b, i) => (
                    <option key={b.id ?? i} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>

                <div className="working-hours-list">
                  {hours.map((h, i) => (
                    <div className="working-hour-row" key={h.weekday}>
                      <strong>{weekdays[i]}</strong>
                      <input aria-label="ساعت شروع" type="time"
                        value={h.start_time}
                        onChange={e => updateHour(i, "start_time", e.target.value)} />
                      <span>تا</span>
                      <input aria-label="ساعت پایان" type="time"
                        value={h.end_time}
                        onChange={e => updateHour(i, "end_time", e.target.value)} />
                    </div>
                  ))}
                </div>

                <p className="setup-hint">
                  برای روز تعطیل، ساعت شروع و پایان را یکسان تنظیم نکن؛
                  در مرحله بعد امکان تعریف روز تعطیل را هم اضافه می‌کنیم.
                </p>

                <div className="setup-actions">
                  <button type="button" className="setup-back" onClick={goBack}>
                    <ArrowRight size={18} /> قبلی
                  </button>
                  <button className="setup-primary" disabled={loading}>
                    {loading ? <LoaderCircle className="spin" /> : <><Save size={18} /> ثبت و پایان راه‌اندازی</>}
                  </button>
                </div>
              </form>
            </>
          )}
        </div>
      </main>
    </div>
  );
}


