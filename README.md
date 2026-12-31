# Void Pro-Config & Config-Gen

[![CI](https://github.com/VoidStudioos/void-pro-config/actions/workflows/ci.yml/badge.svg)](https://github.com/VoidStudioos/void-pro-config/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

<div dir="rtl">

> این مخزن نسخه‌ی یکپارچه و ادغام‌شده‌ی **`void-pro-config`** و **`void-config-gen`** است.

ابزار نصب خودکار و افزایشی (**Add-only**) + **کانفیگ‌ساز مستقل (`config-gen.py`)** برای کانفیگ‌های حرفه‌ای، ضدفیلتر و **نت ملی** روی پنل‌های **PasarGuard**، **Rebecca** و **3x-ui** به‌همراه **وب‌پنل فارسی**.

### این پروژه چه مشکلی را حل می‌کند؟
ساخت دستی ده‌ها اینباند، پیدا کردن پورت‌های آزاد بدون تداخل، تنظیم ArvanCDN، جعل SNI/Host برای نت ملی و تست تک‌تک کانفیگ‌ها روی سرور زمان‌بر و مستعد خطاست. این ابزار تمام این مراحل را به‌صورت افزایشی (بدون دست‌زدن به کانفیگ‌ها و کاربران قبلی) انجام می‌دهد و بهترین کانفیگ سرور را با بنچمارک مشخص می‌کند.

### امکانات پیاده‌سازی‌شده
- **کاملاً افزایشی (بدون تداخل):** هیچ اینباند، هاست، گروه، سرویس یا کاربری از قبل حذف یا ویرایش نمی‌شود؛ یک گروه و کاربر جدید اختصاصی ساخته می‌شود.
- **اسکن خودکار ۲۰ پورت آزاد بدون تداخل:** تمام پورت‌های TCP و UDP سرور و پنل بررسی می‌شوند و ۲۰ پورت کاملاً آزاد برای جایگزینی بدون تداخل انتخاب می‌شوند.
- **پشتیبانی بومی از نت ملی (`--national`):**
  - تشخیص خودکار **ArvanCDN** + تست آی‌پی‌های تمیز آروان ([`arvan-ips.txt`](arvan-ips.txt)) و صدور خودکار گواهی ۱۰ ساله‌ی Origin در صورت عدم دسترسی به Let's Encrypt.
  - کانفیگ اختصاصی **SNI و HTTP Host Spoofing** با دامنه‌های ایرانی (`snapp.ir`، `www.varzesh3.com`، `www.digikala.com`، `www.aparat.com` و دامنه‌های دلخواه).
  - تزریق خودکار **DNS Resolver** داخلی (شکن، الکترو، رادار یا لیست دلخواه) در هسته‌ی Xray پاسارگارد.
- **تست اتصال و بنچمارک بهترین کانفیگ (`★ BEST`):** پس از ساخت، همه‌ی کانفیگ‌ها با Xray محلی تست می‌شوند، پینگ/تأخیر (`ms`) اندازه‌گیری شده و بهترین کانفیگ سرور معرفی می‌شود.
- **کانفیگ‌ساز مستقل ([`config-gen.py`](config-gen.py)):** تولید مستقیم لینک‌های `vless://` / `hy2://` و فایل‌های کامل `Xray-core JSON` (با Fragment، DNS Resolver داخلی، آی‌پی تمیز ArvanCDN/CF و HTTP/SNI Spoofing) بدون نیاز به اتصال به پنل.
- **وب‌پنل فارسی و RTL ([`web-panel.py`](web-panel.py)):** بدون نیاز به نصب هیچ پکیج اضافی (`stdlib` پایتون ۳)، دارای دو تب: **نصب روی پنل پاسارگارد** و **کانفیگ‌ساز مستقل (Void Config-Gen)** با دکمه‌ی یک‌کلیکی پیش‌تنظیم نت ملی، اسکن زنده پورت‌ها و نمایش لحظه‌ای لاگ نصب.

| پنل | اسکریپت | قابلیت‌ها |
|---|---|---|
| **PasarGuard** | [`install-pasarguard.sh`](install-pasarguard.sh) | مدیریت `core/config` و گروه‌ها، نت ملی (ArvanCDN + Spoofing + Resolver)، اسکن ۲۰ پورت آزاد و بنچمارک |
| **Rebecca** | [`install-rebecca.sh`](install-rebecca.sh) | REALITY، TLS، CDN، Hysteria2، PQ Sudoku و OpenVPN |
| **3x-ui** (نسخه‌ی 3.x) | [`install-3xui.sh`](install-3xui.sh) | پشتیبانی از API Token، FinalMask، آی‌پی تمیز و Shadowsocks-2022 |

---

## ۱. نصب تک‌خطی روی سرور پاسارگارد (حالت عادی / بین‌الملل)

روی سرور پنل با دسترسی `root` اجرا کنید:

</div>

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh) --panel-type pasarguard
```

<div dir="rtl">

اجرای بدون سؤال (Non-interactive):

</div>

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh) \
  --panel-type pasarguard \
  --yes \
  --token <ADMIN_TOKEN> \
  --domain direct.example.com \
  --cdn cdn.example.com \
  --configs all \
  --clean 20
```

<div dir="rtl">

---

## ۲. نصب ویژه نت ملی (ArvanCDN + Spoofing + DNS Resolver)

مناسب شرایط محدودیت بین‌الملل، تانل ایران/خارج و عبور از شبکه ملی اطلاعات (راهنمای کامل در [`NATIONAL-NET.md`](NATIONAL-NET.md)):

</div>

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

<div dir="rtl">

---

## ۳. اجرای وب‌پنل فارسی (`web-panel.py`)

</div>

```bash
git clone https://github.com/VoidStudioos/void-pro-config.git
cd void-pro-config
python3 web-panel.py --host 127.0.0.1 --port 8095
```

<div dir="rtl">

- برای دسترسی امن، از SSH Tunnel استفاده کنید (`ssh -L 8095:127.0.0.1:8095 root@SERVER_IP`) و در مرورگر خود `http://127.0.0.1:8095` را باز کنید.
- در بالای وب‌پنل با زدن دکمه‌ی **«🇮🇷 پیش‌تنظیم نت ملی (Arvan + Spoof)»** همه‌ی مقادیر نت ملی به‌طور خودکار پر می‌شوند.

---

## ۴. کانفیگ‌ساز مستقل (`config-gen.py` — ادغام‌شده از `void-config-gen`)

</div>

```bash
# تولید لینک‌های URI ویژه نت ملی (ArvanCDN + Spoofing + Clean IPs)
python3 config-gen.py --mode national --address arvan.example.com --sni snapp.ir,www.varzesh3.com --clean 5

# تولید خروجی کامل Xray-core JSON (دارای Fragment و DNS Resolver داخلی)
python3 config-gen.py --mode national --address arvan.example.com --json -o client.json

# تولید کانفیگ REALITY
python3 config-gen.py --mode reality --address 1.2.3.4 --port 443 --pbk <PUBLIC_KEY> --sid <SHORT_ID> --sni www.varzesh3.com
```

<div dir="rtl">

---

## ۵. راهنمای سوییچ‌ها (CLI Options)

| گزینه | توضیح |
|---|---|
| `--panel-type` | انتخاب پنل: `pasarguard` (یا `pg`)، `rebecca` یا `3x-ui` (پیش‌فرض: تشخیص خودکار) |
| `--national` | فعال‌سازی حالت نت ملی (ArvanCDN، گواهی Origin خودکار، SNI ایرانی، ریسالور داخلی و تست نت ملی) |
| `--sni` | دامنه‌های Spoofing برای REALITY و HTTP Host (مثلاً `snapp.ir,www.varzesh3.com`) |
| `--resolver` | لیست DNS Resolver برای هسته‌ی Xray (مثلاً `178.22.122.100,185.51.200.2,78.157.42.100`) |
| `--domain` | دامنه‌ی مستقیم سرور (DNS-only / ابر خاکستری) |
| `--cdn` | دامنه‌ی پشت ArvanCDN یا Cloudflare (ابر روشن) |
| `--configs` | `all` یا لیست جداشده با کاما: `rv,rx,rg,sp,tv,tx,ws,hu,hy,pq` |
| `--clean N` | تعداد آی‌پی‌های تمیز ArvanCDN یا Cloudflare (بین `0` تا `30`) |
| `--ports auto\|ask` | رفتار در صورت پر بودن پورت (`auto` از مخزن ۲۰ پورت آزاد انتخاب می‌کند) |
| `--email E` | نام کاربری جدیدی که در پنل ساخته می‌شود |
| `--dry-run` | نمایش پلن و پورت‌ها بدون اعمال هیچ تغییری در پنل |
| `--no-bbr` / `--no-test` | رد کردن فعال‌سازی BBR یا رد کردن تست اتصال پایانی |

---

## ۶. جدول کانفیگ‌های پشتیبانی‌شده

| کانفیگ | کد | توضیح |
|---|---|---|
| ⚡ Reality Vision | `rv` | سریع‌ترین و مخفی‌ترین کانفیگ اصلی (پشتیبانی از SNI بین‌المللی و ایرانی) |
| 🌀 Reality XHTTP | `rx` | REALITY روی XHTTP با Padding تصادفی |
| 🔷 Reality gRPC | `rg` | REALITY روی gRPC (`multiMode`) |
| 🎭 HTTP Spoof | `sp` | جعل هدر HTTP Host (`snapp.ir`، `varzesh3.com` و ...) روی TCP ویژه نت ملی |
| 🔐 TLS Vision | `tv` | گواهی معتبر + نسخه‌های Fragment و IPv6 |
| 🛰 TLS / CDN XHTTP | `tx` | قابل استفاده به‌صورت مستقیم و پشت ArvanCDN / Cloudflare |
| 🌐 CDN WebSocket | `ws` | پشت ArvanCDN یا Cloudflare + Fragment + آی‌پی‌های تمیز |
| 🔗 CDN HTTPUpgrade | `hu` | پشت ArvanCDN یا Cloudflare + Fragment |
| 🚄 Hysteria2 | `hy` | بر بستر UDP/QUIC با FinalMask Salamander |
| 🧬 PQ Sudoku | `pq` | VLESS پساکوانتومی (`ML-KEM-768`) با FinalMask Sudoku (نیازمند Xray 26) |
| 🛟 Shadowsocks-2022 | `ss` | پروتکل پشتیبان (مخصوص پنل `3x-ui`) |

---

## ۶. دانلود نسخه آماده (Releases)

علاوه بر نصب تک‌خطی، بسته‌های نسخه‌بندی‌شده (`.tar.gz` و `.zip`) از بخش [Releases](https://github.com/VoidStudioos/void-pro-config/releases) قابل دانلود هستند. تاریخچه‌ی تغییرات هر نسخه در [CHANGELOG.md](CHANGELOG.md) ثبت شده است.

## نیازمندی‌ها
- سیستم‌عامل Ubuntu یا Debian با `python3`، `curl`، `openssl` و `iproute2` (`ss`).
- هسته‌ی **Xray-core 26.x** برای قابلیت‌های FinalMask، Hysteria2 و PQ Sudoku.
- باز کردن پورت‌های اعلام‌شده در پایان نصب در فایروال دیتاسنتر/کلاد (TCP و برای Hysteria2 پروتکل UDP).

## مشارکت در توسعه (Contributing)

گزارش باگ، پیشنهاد بهبود و Pull Request پذیرفته می‌شود:
1. ریپو را Fork کنید و یک شاخه‌ی جدید بسازید (`git checkout -b feat/your-change`).
2. مطمئن شوید همه‌ی فایل‌های متنی و اسکریپت‌ها از پایان خط `LF` استفاده می‌کنند و سینتکس Bash و Python سالم است (`bash -n *.sh` و `python3 -m py_compile web-panel.py`).
3. Pull Request خود را با توضیح دقیق تغییرات ارسال کنید.

## مجوز (License)

منتشرشده تحت مجوز [MIT](LICENSE).

</div>
