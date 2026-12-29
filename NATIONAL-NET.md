# راهنمای کامل نت ملی (ArvanCDN، Spoofing و ریسالور)

اسکریپت `install-pasarguard.sh` و وب‌پنل `web-panel.py` به‌صورت بومی (Native) به حالت **نت ملی (`--national`)** مجهز شده‌اند.

## ۱. قابلیت‌های حالت نت ملی (`--national`)

1. **تشخیص خودکار ArvanCDN و آی‌پی‌های تمیز آروان (`arvan-ips.txt`):**
   - برخلاف نسخه‌ی اصلی که فقط آی‌پی‌های Cloudflare را قبول می‌کرد، رنج‌های رسمی ابر آروان (`185.143.232.0/22`، `92.114.16.0/24`، `94.101.182.0/24`، `37.32.16.0/25` و ...) شناسایی می‌شوند.
   - لینک کلاینت‌ها روی پورت استاندارد `443` آروان تنظیم می‌شود و پورت آزاد سرور برای تنظیم در بخش **سرورهای اصلی / قوانین صفحه (Origin Port)** آروان چاپ می‌شود.
   - در صورت عدم دسترسی به Let's Encrypt در شرایط قطع اینترنت بین‌الملل، گواهی ۱۰ ساله‌ی EC-256 Origin به‌صورت خودکار ساخته می‌شود تا حالت SSL **Full** در آروان کار کند.

2. **کانفیگ‌های SNI و HTTP Host Spoofing (`snapp.ir`، `varzesh3.com` و ...):**
   - **کانفیگ `sp` (`🎭 HTTP Spoof`):** اینباند اختصاصی VLESS + TCP با جعل هدر HTTP (`Host`) که برای هر دامنه (`snapp.ir`، `www.varzesh3.com`، `www.digikala.com`، `www.aparat.com` یا لیست دلخواه `--sni`) لینک مجزا در سابسکریپشن پاسارگارد می‌سازد.
   - **کانفیگ‌های REALITY (`rv`, `rx`, `rg`):** در حالت `--national` یا با `--sni` به‌صورت خودکار دامنه‌های ایرانی دارای TLS 1.3 + H2 (`www.varzesh3.com`، `snapp.ir`، `app.snapp.taxi`، `www.digikala.com`، `www.aparat.com`، `divar.ir`) را تست و انتخاب می‌کنند.

3. **تنظیم خودکار ریسالور (DNS Resolver) در هسته‌ی Xray پاسارگارد (`--resolver`):**
   - ریسالورهای داخلی (پیش‌فرض: شکن `178.22.122.100,185.51.200.2`، الکترو `78.157.42.100`، رادار `10.202.10.202`) به‌همراه مسیردهی `geosite:category-ir` و `UseIPv4` مستقیم در بخش `dns` هسته‌ی Xray پاسارگارد ثبت می‌شوند.

4. **تست و بنچمارک دوحالته (بین‌الملل + نت ملی):**
   - ابتدا اتصال بین‌الملل (`google.com/generate_204`) تست می‌شود و اگر سرور در شبکه‌ی ملی ایزوله باشد، اتصال از طریق `varzesh3.com` بنچمارک (`ms`) شده و سریع‌ترین کانفیگ معرفی می‌شود.

---

## ۲. دستور نصب تک‌خطی ویژه نت ملی (پاسارگارد)

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh) \
  --panel-type pasarguard \
  --yes \
  --national \
  --token <ADMIN_TOKEN> \
  --cdn arvan.example.com \
  --sni snapp.ir,www.varzesh3.com,www.digikala.com,www.aparat.com \
  --resolver 178.22.122.100,185.51.200.2,78.157.42.100,10.202.10.202 \
  --configs rv,rx,sp,ws,hu,tx \
  --clean 10
```

## ۳. اجرا از طریق وب‌پنل فارسی (`web-panel.py`)

```bash
python3 web-panel.py --host 127.0.0.1 --port 8095
```
در بالای صفحه روی دکمه‌ی **«🇮🇷 پیش‌تنظیم نت ملی (Arvan + Spoof)»** کلیک کنید تا حالت نت ملی، دامنه‌های Spoofing (`snapp.ir`، `varzesh3.com` و ...)، ریسالورها و کانفیگ‌های مناسب به‌طور خودکار تنظیم شوند.
