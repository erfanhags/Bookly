
import { useEffect, useMemo, useState } from "react";
import BusinessSetup from "./components/BusinessSetup";
import {
  ArrowLeft,
  ArrowDown,
  Search,
  MapPin,
  Star,
  CalendarDays,
  CalendarCheck,
  Sparkles,
  Heart,
  Menu,
  X,
  ChevronDown,
  UserRound,
  Store,
  LayoutDashboard,
  LogOut,
  Bell,
  BriefcaseBusiness,
  CheckCircle2,
  ShieldCheck,
  MapPinned,
  SlidersHorizontal,
} from "lucide-react";
import AuthPage from "./components/AuthPage";
import CustomerExperience from "./pages/CustomerExperience";
import BusinessPanel from "./pages/BusinessPanel";
import type { AuthUser } from "./services/auth";
import FooterPages from "./pages/FooterPages";
type Page =
  | "home"
  | "contact"
  | "faq"
  | "rules"
  | "customer"
  | "business-login"
  | "business-signup"
  | "customer-login"
  | "customer-signup"
  | "business-dashboard"
  | "business-setup"
  | "business-forgot";

type Category =
  | "همه"
  | "آرایشگاه"
  | "زیبایی"
  | "پزشکی"
  | "ورزشی"
  | "سلامت";

type Place = {
  id: number;
  name: string;
  category: Category;
  area: string;
  rating: string;
  reviews: string;
  price: string;
  image: string;
  tag: string;
};

const categories: Category[] = [
  "همه",
  "آرایشگاه",
  "زیبایی",
  "پزشکی",
  "ورزشی",
  "سلامت",
];

const places: Place[] = [
  {
    id: 1,
    name: "سالن زیبایی آوینا",
    category: "زیبایی",
    area: "تهران، سعادت‌آباد",
    rating: "۴.۹",
    reviews: "۲۴۸",
    price: "از ۳۵۰ هزار تومان",
    image: "/images/salon-interior.jpg",
    tag: "محبوب",
  },
  {
    id: 2,
    name: "استودیو مو و زیبایی رُز",
    category: "آرایشگاه",
    area: "تهران، شهرک غرب",
    rating: "۴.۸",
    reviews: "۱۸۶",
    price: "از ۲۵۰ هزار تومان",
    image: "/images/salon-stylist.jpg",
    tag: "نوبت امروز",
  },
  {
    id: 3,
    name: "کلینیک پوست و مو آریا",
    category: "پزشکی",
    area: "تهران، ونک",
    rating: "۴.۹",
    reviews: "۳۱۲",
    price: "از ۵۰۰ هزار تومان",
    image: "/images/clinic.jpg",
    tag: "دارای مجوز",
  },
  {
    id: 4,
    name: "باشگاه فیت‌لند",
    category: "ورزشی",
    area: "تهران، پونک",
    rating: "۴.۷",
    reviews: "۹۴",
    price: "از ۱۸۰ هزار تومان",
    image: "/images/gym.svg",
    tag: "پیشنهاد ویژه",
  },
];

function App() {
  const getInitialPage = (): Page => {
    const path = window.location.pathname;
    if (path === "/contact") return "contact";
    if (path === "/faq") return "faq";
    if (path === "/rules") return "rules";
    return "home";
  };

  const [page, setPage] = useState<Page>(getInitialPage);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [category, setCategory] = useState<Category>("همه");
  const [search, setSearch] = useState("");
  const [location, setLocation] = useState("تهران");
  const [selectedPlace, setSelectedPlace] = useState<number | null>(null);
  const [toast, setToast] = useState("");

  const notify = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(""), 3000);
  };

  const go = (next: Page) => {
    const paths: Partial<Record<Page, string>> = {
      home: "/",
      contact: "/contact",
      faq: "/faq",
      rules: "/rules",
    };

    const nextPath = paths[next] ?? "/";
    if (window.location.pathname !== nextPath) {
      window.history.pushState({}, "", nextPath);
    }

    setPage(next);
    setMobileMenu(false);
    setSelectedPlace(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  useEffect(() => {
    const handlePopState = () => {
      const path = window.location.pathname;

      if (path === "/contact") setPage("contact");
      else if (path === "/faq") setPage("faq");
      else if (path === "/rules") setPage("rules");
      else setPage("home");

      window.scrollTo({ top: 0, behavior: "smooth" });
    };

    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  useEffect(() => {
    const handler = (event: Event) => {
      const customEvent = event as CustomEvent<Page>;
      go(customEvent.detail);
    };

    window.addEventListener("bookly-auth-switch", handler);

    return () => {
      window.removeEventListener("bookly-auth-switch", handler);
    };
  }, []);

  const filteredPlaces = useMemo(() => {
    return places.filter((place) => {
      const matchesCategory =
        category === "همه" || place.category === category;

      const query = search.trim().toLowerCase();

      const matchesSearch =
        !query ||
        place.name.toLowerCase().includes(query) ||
        place.area.toLowerCase().includes(query) ||
        place.category.toLowerCase().includes(query);

      return matchesCategory && matchesSearch;
    });
  }, [category, search]);

  const Header = ({ dashboard = false }: { dashboard?: boolean }) => (
    <header className="topbar">
      <div className="topbar-inner">
        <button
          className="brand"
          onClick={() => go("home")}
          aria-label="صفحه اصلی"
        >
          <span className="brand-mark">
            <CalendarCheck size={22} />
          </span>
          <span>
            bookly<span className="brand-dot">.</span>
          </span>
        </button>

        {dashboard ? (
          <div className="topbar-actions">
            <button
              className="icon-btn"
              onClick={() => notify("اعلان جدیدی ندارید.")}
            >
              <Bell size={19} />
            </button>

            <div className="profile-chip">
              <span className="avatar">م</span>
              <span>مدیر کسب‌وکار</span>
              <ChevronDown size={15} />
            </div>

            <button
              className="text-btn"
              onClick={() => {
                localStorage.removeItem("bookly_access_token");
                window.location.reload();
              }}
            >
              <LogOut size={16} />
              خروج
            </button>
          </div>
        ) : (
          <>
            <nav className="desktop-nav">
              <button onClick={() => go("customer")}>
                کشف کسب‌وکارها
              </button>
              <a href="#how">چطور کار می‌کند؟</a>
              <a href="#features">امکانات</a>
            </nav>

            <div className="topbar-actions">
              <button
                className="text-btn"
                onClick={() => go("business-login")}
              >
                ورود کسب‌وکار
              </button>

              <button
                className="btn btn-primary btn-small"
                onClick={() => go("customer")}
              >
                رزرو نوبت
                <ArrowLeft size={16} />
              </button>

              <button
                className="mobile-menu-btn"
                onClick={() => setMobileMenu(!mobileMenu)}
                aria-label="باز کردن منو"
              >
                {mobileMenu ? <X /> : <Menu />}
              </button>
            </div>
          </>
        )}
      </div>

      {mobileMenu && (
        <div className="mobile-menu">
          <button onClick={() => go("customer")}>
            کشف کسب‌وکارها
          </button>

          <button onClick={() => go("business-login")}>
            ورود کسب‌وکار
          </button>

          <button onClick={() => go("business-signup")}>
            ثبت کسب‌وکار
          </button>

          <button onClick={() => go("customer-login")}>
            ورود مشتری
          </button>
        </div>
      )}
    </header>
  );

  const Footer = () => (
    <footer className="footer">
      <div className="footer-top">
        <div>
          <div className="brand footer-brand">
            <span className="brand-mark">
              <CalendarCheck size={21} />
            </span>
            <span>
              bookly<span className="brand-dot">.</span>
            </span>
          </div>

          <p>
            رزرو آسان، مدیریت هوشمند.
            <br />
            همه نوبت‌ها، یک‌جا.
          </p>
        </div>

        <div>
          <b>دسترسی سریع</b>
          <button onClick={() => go("customer")}>
            جست‌وجوی خدمات
          </button>
          <button onClick={() => go("business-signup")}>
            ثبت کسب‌وکار
          </button>
          <a href="#how">راهنمای استفاده</a>
        </div>

        <div>
          <b>پشتیبانی</b>
          <a href="/contact" onClick={(e) => { e.preventDefault(); go("contact"); }}>
  تماس با ما
</a>

<a href="/faq" onClick={(e) => { e.preventDefault(); go("faq"); }}>
  سؤالات متداول
</a>

<a href="/rules" onClick={(e) => { e.preventDefault(); go("rules"); }}>
  قوانین و حریم خصوصی
</a>
        </div>

        <div className="footer-callout">
          <Sparkles size={20} />
          <b>نوبت بعدی‌ات رو پیدا کن</b>
          <span>
            با بوکلی، زمانت رو بهتر مدیریت کن.
          </span>

          <button
            className="btn btn-light"
            onClick={() => go("customer")}
          >
            شروع جست‌وجو
            <ArrowLeft size={16} />
          </button>
        </div>
      </div>

      <div className="footer-bottom">
        <span>© ۲۰۲۶ Bookly. تمام حقوق محفوظ است.</span>
        <span>ساخته‌شده برای تجربه‌ای ساده‌تر</span>
      </div>
    </footer>
  );

  const Home = () => (
    <>
      <Header />

      <main>
        <section className="hero">
          <div className="hero-glow glow-one" />
          <div className="hero-glow glow-two" />

          <div className="hero-content">
            <div className="eyebrow">
              <span className="eyebrow-dot" />
              پلتفرم هوشمند رزرو و مدیریت نوبت
            </div>

            <h1>
              زمانت ارزشمنده؛
              <br />
              <span>نوبتت رو هوشمندانه</span> رزرو کن.
            </h1>

            <p className="hero-copy">
              بوکلی پلی بین کسب‌وکارهای حرفه‌ای و آدم‌هایی است
              که برای وقت‌شان ارزش قائل‌اند. مسیر خودت را انتخاب کن.
            </p>

            <div className="hero-actions">
              <button
                className="btn btn-primary btn-large"
                onClick={() => go("customer")}
              >
                می‌خوام نوبت رزرو کنم
                <ArrowLeft size={18} />
              </button>

              <button
                className="btn btn-outline btn-large"
                onClick={() => go("business-signup")}
              >
                می‌خوام کسب‌وکارم رو ثبت کنم
                <ArrowLeft size={18} />
              </button>
            </div>

            <div className="hero-proof">
              <div className="proof-avatars">
                <span>م</span>
                <span>س</span>
                <span>ن</span>
                <span>+</span>
              </div>

              <div>
                <b>یک تجربه بهتر برای همه</b>
                <small>
                  رزرو راحت برای مشتری، مدیریت ساده برای کسب‌وکار
                </small>
              </div>
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-photo-main">
              <img
                src="/images/hero-salon.jpg"
                alt="فضای مدرن سالن زیبایی"
              />
              <div className="photo-shade" />
            </div>

            <div className="floating-card booking-float">
              <div className="float-icon">
                <CalendarDays size={20} />
              </div>

              <div>
                <b>رزرو شما ثبت شد!</b>
                <small>امروز · ساعت ۱۷:۳۰</small>
              </div>

              <CheckCircle2
                className="float-check"
                size={19}
              />
            </div>

            <div className="floating-card rating-float">
              <div className="rating-star">
                <Star size={15} fill="currentColor" />
              </div>

              <div>
                <b>۴.۹ از ۵</b>
                <small>رضایت مشتریان</small>
              </div>
            </div>

            <div className="hero-sticker">
              <Sparkles size={18} />
              <span>وقتشه راحت‌تر زندگی کنی</span>
            </div>
          </div>

          <div className="hero-bottom-line">
            <span>یک انتخاب، دو تجربه متفاوت</span>
            <span>
              اسکرول کن و بیشتر آشنا شو
              <ArrowDown />
            </span>
          </div>
        </section>

        <section className="choice-section section-wrap">
          <div className="section-heading centered">
            <span className="eyebrow">از کجا شروع کنیم؟</span>

            <h2>
              بوکلی برای <em>هر دو طرف</em> ساخته شده.
            </h2>

            <p>
              چه صاحب یک کسب‌وکار باشی، چه دنبال یک خدمت خوب بگردی؛
              اینجا مسیر مخصوص خودت را داری.
            </p>
          </div>

          <div className="choice-grid">
            <article className="choice-card business-choice">
              <div className="choice-image">
                <img
                  src="/images/salon-interior.jpg"
                  alt="مدیریت سالن زیبایی"
                />

                <span className="image-label">
                  <Store size={15} />
                  برای صاحبان کسب‌وکار
                </span>
              </div>

              <div className="choice-body">
                <div className="choice-icon">
                  <BriefcaseBusiness size={22} />
                </div>

                <h3>
                  کسب‌وکارت رو حرفه‌ای‌تر مدیریت کن.
                </h3>

                <p>
                  از برنامه کاری و کارکنان تا رزروها و گزارش‌ها؛
                  همه‌چیز در یک پنل منظم و ساده.
                </p>

                <ul>
                  <li>
                    <CheckCircle2 />
                    مدیریت نوبت‌ها و مشتریان
                  </li>
                  <li>
                    <CheckCircle2 />
                    تعریف خدمات، کارکنان و شعبه‌ها
                  </li>
                  <li>
                    <CheckCircle2 />
                    گزارش عملکرد و رشد کسب‌وکار
                  </li>
                </ul>

                <button
                  className="btn btn-dark btn-full"
                  onClick={() => go("business-signup")}
                >
                  ثبت کسب‌وکار من
                  <ArrowLeft size={17} />
                </button>

                <button
                  className="sub-link"
                  onClick={() => go("business-login")}
                >
                  قبلاً ثبت‌نام کردی؟ ورود به پنل
                </button>
              </div>
            </article>

            <article className="choice-card customer-choice">
              <div className="choice-image">
                <img
                  src="/images/customer-phone.jpg"
                  alt="مشتری در حال استفاده از موبایل"
                />

                <span className="image-label">
                  <UserRound size={15} />
                  برای متقاضیان رزرو
                </span>
              </div>

              <div className="choice-body">
                <div className="choice-icon">
                  <CalendarDays size={22} />
                </div>

                <h3>
                  خدمت موردنظرت رو در زمان دلخواه پیدا کن.
                </h3>

                <p>
                  کسب‌وکارهای اطرافت رو ببین، مقایسه کن
                  و بدون تماس تلفنی نوبت بگیر.
                </p>

                <ul>
                  <li>
                    <CheckCircle2 />
                    جست‌وجو بر اساس موقعیت و دسته‌بندی
                  </li>
                  <li>
                    <CheckCircle2 />
                    مشاهده قیمت، امتیاز و خدمات
                  </li>
                  <li>
                    <CheckCircle2 />
                    انتخاب زمان و پیگیری نوبت
                  </li>
                </ul>

                <button
                  className="btn btn-primary btn-full"
                  onClick={() => go("customer")}
                >
                  پیدا کردن نوبت
                  <ArrowLeft size={17} />
                </button>

                <button
                  className="sub-link"
                  onClick={() => go("customer-login")}
                >
                  حساب کاربری داری؟ ورود
                </button>
              </div>
            </article>
          </div>
        </section>

        <section className="features-section" id="features">
          <div className="section-wrap">
            <div className="section-heading">
              <span className="eyebrow">چرا بوکلی؟</span>

              <h2>
                کمتر درگیر هماهنگی؛
                <br />
                <em>بیشتر درگیر زندگی.</em>
              </h2>

              <p>
                ابزارهایی که تجربه رزرو و مدیریت نوبت را
                برای هر دو طرف ساده‌تر می‌کنند.
              </p>
            </div>

            <div className="feature-grid">
              <div className="feature-card">
                <span><Search /></span>
                <h3>پیدا کردن راحت</h3>
                <p>
                  کسب‌وکارها و خدمات مناسب را بر اساس نیازت پیدا کن.
                </p>
              </div>

              <div className="feature-card">
                <span><CalendarCheck /></span>
                <h3>رزرو بدون تماس</h3>
                <p>
                  زمان‌های خالی را ببین و در چند قدم نوبتت را ثبت کن.
                </p>
              </div>

              <div className="feature-card">
                <span><LayoutDashboard /></span>
                <h3>مدیریت یکپارچه</h3>
                <p>
                  صاحبان کسب‌وکار تمام برنامه‌هایشان را یک‌جا مدیریت می‌کنند.
                </p>
              </div>

              <div className="feature-card">
                <span><ShieldCheck /></span>
                <h3>اطلاعات شفاف</h3>
                <p>
                  جزئیات خدمات و قیمت‌ها را پیش از رزرو مشاهده کن.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="how-section section-wrap" id="how">
          <div className="section-heading centered">
            <span className="eyebrow">شروع آسونه</span>
            <h2>
              سه قدم تا یک تجربه <em>بهتر</em>
            </h2>
          </div>

          <div className="steps">
            <div className="step">
              <span>۰۱</span>
              <div className="step-icon"><UserRound /></div>
              <h3>مسیرت رو انتخاب کن</h3>
              <p>مشتری هستی یا صاحب کسب‌وکار؟</p>
            </div>

            <div className="step">
              <span>۰۲</span>
              <div className="step-icon"><Search /></div>
              <h3>اطلاعاتت رو وارد کن</h3>
              <p>خدمتت رو پیدا کن یا کسب‌وکارت رو بساز.</p>
            </div>

            <div className="step">
              <span>۰۳</span>
              <div className="step-icon"><Sparkles /></div>
              <h3>از بوکلی استفاده کن</h3>
              <p>نوبت بگیر یا همه‌چیز رو مدیریت کن.</p>
            </div>
          </div>
        </section>

        <section className="final-cta">
          <div>
            <span className="eyebrow light-eyebrow">
              همین امروز شروع کن
            </span>

            <h2>
              وقتشه نوبت‌دهی،
              <br />
              ساده‌تر از همیشه باشه.
            </h2>

            <p>
              بوکلی رو برای مسیر خودت امتحان کن.
            </p>
          </div>

          <div className="final-cta-actions">
            <button
              className="btn btn-light btn-large"
              onClick={() => go("customer")}
            >
              رزرو نوبت
              <ArrowLeft size={18} />
            </button>

            <button
              className="btn btn-glass btn-large"
              onClick={() => go("business-signup")}
            >
              ثبت کسب‌وکار
              <ArrowLeft size={18} />
            </button>
          </div>

          <div className="cta-orb" />
        </section>
      </main>

      <Footer />
    </>
  );


  const authPages: Page[] = [
    "business-login",
    "business-signup",
    "customer-login",
    "customer-signup",
    "business-forgot",
  ];

const handleAuthSuccess = (user: AuthUser) => {
  notify("ورود با موفقیت انجام شد.");

  if (user.role === "business_owner") {
    go(page === "business-signup" ? "business-setup" : "business-dashboard");
  } else {
    go("customer");
  }
};

  return (
    <>
      {page === "home" && (
        <>
          <Home />
        </>
      )}
      {page === "contact" && <FooterPages page="contact" />}
      {page === "faq" && <FooterPages page="faq" />}
      {page === "rules" && <FooterPages page="rules" />}

      {page === "customer" && <CustomerExperience />}
      
      
      {authPages.includes(page) && (
        <AuthPage
          kind={
            page as
              | "business-login"
              | "business-signup"
              | "customer-login"
              | "customer-signup"
              | "business-forgot"
          }
          onCancel={() => go("home")}
          onSuccess={handleAuthSuccess}
        />
      )}

      {page === "business-dashboard" && <BusinessPanel />}

      {page === "business-setup" && (
  <BusinessSetup
    onComplete={() => go("business-dashboard")}
    onLogout={() => {
      localStorage.removeItem("bookly_access_token");
      window.location.reload();
    }}
  />
)}

      {toast && (
        <div className="toast">
          <CheckCircle2 size={17} />
          {toast}
        </div>
      )}
    </>
  );
}

export default App;








