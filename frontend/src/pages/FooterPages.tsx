import "./FooterPages.css";

type FooterPageType = "contact" | "faq" | "rules";

type Props = {
  page: FooterPageType;
};

const pageContent = {
  contact: {
    title: "تماس با ما",
    subtitle: "ما همیشه آماده شنیدن نظرات و پاسخ‌گویی به شما هستیم.",
  },
  faq: {
    title: "سؤالات متداول",
    subtitle: "پاسخ سؤالات رایج درباره استفاده از بوکلی.",
  },
  rules: {
    title: "قوانین و حریم خصوصی",
    subtitle: "شرایط استفاده از خدمات و نحوه حفاظت از اطلاعات شما.",
  },
};

export default function FooterPages({ page }: Props) {
  const content = pageContent[page];

  return (
    <div className="standalone-page" dir="rtl">
      <header className="standalone-header">
        <a href="/" className="standalone-logo">
          Bookly
        </a>
        <a href="/" className="standalone-home">
          بازگشت به صفحه اصلی
        </a>
      </header>

      <main className="standalone-content">
        <div className="standalone-heading">
          <span className="standalone-label">BOOKLY</span>
          <h1>{content.title}</h1>
          <p>{content.subtitle}</p>
        </div>

        {page === "contact" && (
          <section className="standalone-card">
            <h2>راه‌های ارتباطی</h2>
            <p>
              برای دریافت راهنمایی، گزارش مشکل یا ارسال پیشنهاد می‌توانید
              از راه‌های ارتباطی زیر استفاده کنید.
            </p>
            <div className="contact-item">
              <strong>ایمیل:</strong>
              <span>support@bookly.ir</span>
            </div>
            <div className="contact-item">
              <strong>پشتیبانی:</strong>
              <span>به‌زودی در دسترس خواهد بود.</span>
            </div>
          </section>
        )}

        {page === "faq" && (
          <section className="standalone-card">
            <h2>پرسش‌های متداول</h2>
            <details>
              <summary>بوکلی چیست؟</summary>
              <p>
                بوکلی بستری برای پیدا کردن کسب‌وکارها و رزرو آنلاین خدمات
                مختلف است.
              </p>
            </details>
            <details>
              <summary>چطور نوبت رزرو کنم؟</summary>
              <p>
                کسب‌وکار موردنظر خود را انتخاب کنید، خدمات و زمان مناسب را
                مشخص کنید و مراحل رزرو را ادامه دهید.
              </p>
            </details>
            <details>
              <summary>آیا برای رزرو باید حساب کاربری داشته باشم؟</summary>
              <p>
                برای استفاده از امکانات رزرو و مدیریت نوبت‌ها باید وارد
                حساب کاربری خود شوید.
              </p>
            </details>
            <details>
              <summary>چطور می‌توانم کسب‌وکار خودم را ثبت کنم؟</summary>
              <p>
                از بخش ثبت‌نام صاحبان کسب‌وکار وارد شوید و اطلاعات مجموعه
                خود را ثبت کنید.
              </p>
            </details>
          </section>
        )}

        {page === "rules" && (
          <section className="standalone-card">
            <h2>قوانین استفاده از بوکلی</h2>
            <p>
              کاربران موظف‌اند اطلاعات صحیح و معتبر در حساب کاربری خود
              وارد کنند.
            </p>
            <p>
              ثبت رزرو به معنی پذیرش شرایط ارائه خدمات توسط کسب‌وکار
              انتخاب‌شده است.
            </p>
            <p>
              هرگونه سوءاستفاده از سامانه، ایجاد رزروهای غیرواقعی یا
              اختلال در عملکرد خدمات ممنوع است.
            </p>

            <h2>حریم خصوصی</h2>
            <p>
              اطلاعات کاربران برای ارائه خدمات رزرو و مدیریت حساب
              استفاده می‌شود.
            </p>
            <p>
              بوکلی متعهد است از اطلاعات کاربران در چارچوب قوانین
              و مقررات مربوطه محافظت کند.
            </p>
          </section>
        )}
      </main>

      <footer className="standalone-footer">
        © بوکلی - تمامی حقوق محفوظ است.
      </footer>
    </div>
  );
}
