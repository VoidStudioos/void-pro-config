# void-pro-config

<div dir="rtl">

نسخه‌ی شخصی‌سازی‌شده‌ی `pro-config` برای **پنل پاسارگارد (PasarGuard)** به‌همراه پشتیبانی از **Rebecca** و **3x-ui**، شامل:

- **نصب افزایشی (Add-only):** هیچ اینباند، هاست، گروه یا کاربری از قبل حذف یا ویرایش نمی‌شود.
- **اسکن خودکار ۲۰ پورت آزاد بدون تداخل:** قبل از ساخت اینباندها، پورت‌های TCP و UDP سرور و پنل بررسی می‌شوند و ۲۰ پورت آزاد به‌عنوان مخزن جایگزین انتخاب می‌شوند.
- **بنچمارک و معرفی بهترین کانفیگ سرور:** پس از نصب، تمامی کانفیگ‌ها با Xray محلی تست شده و بر اساس زمان پاسخ (`ms`) مرتب می‌شوند تا بهترین گزینه برای سرور مشخص شود.
- **پشتیبانی کامل از نت ملی (`--national`):** تشخیص خودکار **ArvanCDN** + آی‌پی‌های تمیز آروان ([arvan-ips.txt](arvan-ips.txt))، ساخت گواهی Origin خودکار در شرایط عدم دسترسی به Let's Encrypt، کانفیگ **HTTP Host / REALITY SNI Spoofing** (`snapp.ir`، `varzesh3.com`، `digikala.com`، `aparat.com`) و تنظیم خودکار **DNS Resolver** داخلی در هسته‌ی Xray (راهنمای کامل: [NATIONAL-NET.md](NATIONAL-NET.md)).
- **وب‌پنل فارسی و RTL (`web-panel.py`):** رابط وب سبک و بدون نیاز به هیچ پکیج اضافی (فقط پایتون ۳ استاندارد) با دکمه‌ی یک‌کلیکی پیش‌تنظیم نت ملی، اسکن ۲۰ پورت آزاد، انتخاب کانفیگ‌ها و نمایش زنده‌ی خروجی.

| پنل | اسکریپت | توضیح |
|---|---|---|
| **PasarGuard** | `install-pasarguard.sh` | پشتیبانی از `core/config`، گروه‌ها، اسکن ۲۰ پورت آزاد و بنچمارک |
| **Rebecca** | `install-rebecca.sh` | شامل OpenVPN |
| **3x-ui** نسخه‌ی 3.x | `install-3xui.sh` | پشتیبانی از API Token و FinalMask |

## نصب تک‌خطی (پاسارگارد)

روی سرور پنل، با کاربر `root`:

</div>

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh) --panel-type pasarguard
```

<div dir="rtl">

یا با تشخیص خودکار پنل:

</div>

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh)
```

<div dir="rtl">

### اجرای بدون سؤال (Non-interactive)

</div>

```bash
bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh) \
  --panel-type pasarguard --yes --token <ADMIN_TOKEN> --domain my.example.com --cdn cdn.example.com --configs all --clean 20
```

| گزینه | توضیح |
|---|---|
| `--panel-type` | `pasarguard` (یا `pg`)، `rebecca` یا `3x-ui` |
| `--national` | فعال‌سازی حالت نت ملی (ArvanCDN، گواهی Origin خودکار، SNI ایرانی، ریسالور داخلی و تست نت ملی) |
| `--sni` | لیست دامنه‌های Spoofing برای REALITY و HTTP Host (مثلاً `snapp.ir,www.varzesh3.com`) |
| `--resolver` | لیست DNS Resolver برای هسته‌ی Xray (مثلاً `178.22.122.100,185.51.200.2,78.157.42.100`) |
| `--configs` | `all` یا لیست جداشده با کاما: `rv,rx,rg,sp,tv,tx,ws,hu,hy,pq` |
| `--clean N` | تعداد کانفیگ‌های آی‌پی تمیز Cloudflare (بین ۰ تا ۳۰) |
| `--ports auto\|ask` | رفتار در صورت تداخل پورت |
| `--email E` | نام کاربری جدید |
| `--dry-run` | نمایش برنامه بدون اعمال تغییر |
| `--no-bbr`, `--no-test` | رد کردن فعال‌سازی BBR یا تست اتصال |

<div dir="rtl">

## وب‌پنل فارسی (`web-panel.py`)

</div>

```bash
git clone https://github.com/VoidStudioos/void-pro-config.git
cd void-pro-config
python3 web-panel.py --host 0.0.0.0 --port 8095
```

<div dir="rtl">

سپس در مرورگر آدرس `http://SERVER_IP:8095` را باز کنید (برای امنیت بیشتر پیشنهاد می‌شود از `--host 127.0.0.1` با SSH tunnel استفاده کنید).

## کانفیگ‌های پشتیبانی‌شده

| کانفیگ | کد | توضیح |
|---|---|---|
| ⚡ Reality Vision | `rv` | اصلی؛ سریع‌ترین و مخفی‌ترین |
| 🌀 Reality XHTTP | `rx` | REALITY روی XHTTP با پدینگ |
| 🔷 Reality gRPC | `rg` | REALITY روی gRPC |
| 🎭 HTTP Spoof | `sp` | جعل هدر HTTP Host (`snapp.ir`, `varzesh3.com`, ...) ویژه نت ملی |
| 🔐 TLS Vision | `tv` | با گواهی واقعی + Fragment و IPv6 |
| 🛰 TLS XHTTP | `tx` | مستقیم و از طریق CDN |
| 🌐 CDN WS | `ws` | از طریق Cloudflare + آی‌پی‌های تمیز |
| 🔗 CDN HTTPUpgrade | `hu` | از طریق Cloudflare |
| 🚄 Hysteria2 | `hy` | روی UDP/QUIC با FinalMask Salamander |
| 🧬 PQ Sudoku | `pq` | VLESS پست‌کوانتومی با FinalMask Sudoku |
| 🛟 Shadowsocks-2022 | `ss` | پشتیبان |

## نیازمندی‌ها

- Ubuntu یا Debian با `python3`، `curl`، `openssl` و `ss`.
- Xray-core نسخه‌ی **26.x** برای FinalMask، Hysteria2 و Sudoku.
- باز کردن پورت‌های گزارش‌شده در پایان نصب در فایروال کلاد (IPv4 و IPv6، و UDP برای Hysteria2).

## License

MIT
</div>
