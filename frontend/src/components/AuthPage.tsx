
import { useState, type FormEvent } from "react";
import { ArrowLeft, ArrowRight, CalendarCheck, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import type { AuthUser } from "../services/auth";

type AuthKind =
  | "business-login"
  | "business-signup"
  | "customer-login"
  | "customer-signup"
  | "business-forgot";

interface AuthPageProps {
  kind: AuthKind;
  onCancel: () => void;
  onSuccess: (user: AuthUser) => void;
}

export default function AuthPage({
  kind,
  onCancel,
  onSuccess,
}: AuthPageProps) {
  const { login, register } = useAuth();

  const isBusiness = kind.startsWith("business");
  const isSignup = kind.endsWith("signup");
  const isForgot = kind === "business-forgot";

  const [name, setName] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const title = isForgot
    ? "بازیابی رمز عبور"
    : isSignup
      ? isBusiness
        ? "کسب‌وکارت را به بوکلی بیاور."
        : "به خانواده بوکلی خوش آمدی."
      : isBusiness
        ? "به پنل کسب‌وکارت خوش آمدی."
        : "خوش برگشتی!";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (isForgot) {
      setError("قابلیت بازیابی رمز عبور هنوز به بک‌اند اضافه نشده است.");
      return;
    }

    setLoading(true);

    try {
      if (isSignup) {
        const isEmail = identifier.includes("@");

        await register({
          full_name: name.trim(),
          ...(isEmail
            ? { email: identifier.trim() }
            : { phone: identifier.trim() }),
          password,
          role: isBusiness ? "business_owner" : "customer",
          ...(isBusiness
            ? { business_name: businessName.trim() }
            : {}),
        });
      } else {
        await login(identifier.trim(), password);
      }

      const currentUser = await import("../services/auth")
        .then((module) => module.getCurrentUser());

      onSuccess(currentUser);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "عملیات ناموفق بود. دوباره تلاش کن."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-side">
        <button className="brand auth-brand" onClick={onCancel}>
          <span className="brand-mark">
            <CalendarCheck size={22} />
          </span>
          <span>bookly<span className="brand-dot">.</span></span>
        </button>

        <div className="auth-side-content">
          <span className="eyebrow light-eyebrow">
            {isBusiness ? "ویژه صاحبان کسب‌وکار" : "رزرو آسان، تجربه بهتر"}
          </span>
          <h2>
            {isBusiness
              ? "نوبت‌دهی هوشمند، رشد کسب‌وکار."
              : "برای وقتت ارزش قائل شو."}
          </h2>
          <p>
            {isBusiness
              ? "با ابزارهای بوکلی، برنامه‌ها و مشتریانت را منظم‌تر مدیریت کن."
              : "خدمات موردنظرت را پیدا کن و در زمان دلخواه رزرو کن."}
          </p>
          <div className="auth-benefits">
            <span>✓ ساده و سریع</span>
            <span>✓ همیشه در دسترس</span>
            <span>✓ تجربه‌ای یکپارچه</span>
          </div>
        </div>

        <div className="auth-side-bottom">
          Bookly · زمانت ارزشمنده.
        </div>
      </div>

      <div className="auth-main">
        <button className="back-home" onClick={onCancel}>
          <ArrowRight size={17} /> بازگشت به صفحه اصلی
        </button>

        <div className="auth-box">
          <div className="auth-mobile-brand">
            <span className="brand-mark">
              <CalendarCheck size={20} />
            </span>
            <b>bookly<span className="brand-dot">.</span></b>
          </div>

          <div className="auth-heading">
            <span className="eyebrow">
              {isBusiness ? "فضای کسب‌وکار" : "فضای مشتریان"}
            </span>
            <h1>{title}</h1>
            <p>
              {isSignup
                ? "اطلاعات اولیه را وارد کن تا شروع کنیم."
                : "اطلاعات حساب کاربری‌ات را وارد کن."}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="auth-form">
            {isSignup && (
              <label>
                نام و نام خانوادگی
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="مثلاً سارا محمدی"
                  minLength={2}
                  required
                />
              </label>
            )}

            {isBusiness && isSignup && (
              <label>
                نام کسب‌وکار
                <input
                  value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)}
                  placeholder="مثلاً سالن زیبایی آوینا"
                  minLength={2}
                  required
                />
              </label>
            )}

            <label>
              ایمیل یا شماره موبایل
              <input
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="ایمیل یا شماره موبایل"
                autoComplete="username"
                required
              />
            </label>

            {!isForgot && (
              <label>
                رمز عبور
                <div className="password-field">
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="حداقل ۸ کاراکتر"
                    minLength={8}
                    autoComplete={
                      isSignup ? "new-password" : "current-password"
                    }
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? "مخفی کردن" : "نمایش"}
                  </button>
                </div>
              </label>
            )}

            {error && (
              <div role="alert" className="auth-error">
                {error}
              </div>
            )}

            {!isSignup && !isForgot && isBusiness && (
              <div className="form-meta">
                <span />
                <button type="button" onClick={() => setError("بازیابی رمز عبور هنوز فعال نشده است.")}>
                  فراموشی رمز عبور؟
                </button>
              </div>
            )}

            <button
              className="btn btn-primary btn-full btn-large"
              type="submit"
              disabled={loading}
            >
              {loading
                ? "لطفاً صبر کن..."
                : isSignup
                  ? "ساخت حساب کاربری"
                  : "ورود به حساب"}
              {!loading && <ArrowLeft size={18} />}
            </button>
          </form>

          <div className="auth-switch">
            {isSignup ? "قبلاً حساب ساختی؟" : "هنوز حساب کاربری نداری؟"}
            <button
              type="button"
              onClick={() => {
                const next = isBusiness
                  ? isSignup
                    ? "business-login"
                    : "business-signup"
                  : isSignup
                    ? "customer-login"
                    : "customer-signup";

                window.dispatchEvent(
                  new CustomEvent("bookly-auth-switch", {
                    detail: next,
                  })
                );
              }}
            >
              {isSignup ? "وارد شو" : "ثبت‌نام کن"}
            </button>
          </div>

          <div className="auth-security">
            <ShieldCheck size={16} />
            اطلاعات حساب تو با امنیت نگهداری می‌شود.
          </div>
        </div>
      </div>
    </div>
  );
}
