#!/usr/bin/env python3
"""
void-pro-config Web Panel (zero external dependencies - Python 3 stdlib only)
Run on the PasarGuard server:
    python3 web-panel.py --port 8095
"""
import argparse
import json
import os
import re
import socket
import subprocess
import threading
import importlib.util
import ssl
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INSTALLER = os.path.join(SCRIPT_DIR, "install-pasarguard.sh")
CONFIG_GEN_PATH = os.path.join(SCRIPT_DIR, "config-gen.py")
SCANNER_PATH = os.path.join(SCRIPT_DIR, "scanner.py")

_cg_spec = importlib.util.spec_from_file_location("config_gen", CONFIG_GEN_PATH)
config_gen = importlib.util.module_from_spec(_cg_spec)
_cg_spec.loader.exec_module(config_gen)

_sc_spec = importlib.util.spec_from_file_location("scanner", SCANNER_PATH)
scanner = importlib.util.module_from_spec(_sc_spec)
_sc_spec.loader.exec_module(scanner)

STATE = {
    "running": False,
    "output": "",
    "exit_code": None,
}
STATE_LOCK = threading.Lock()


def scan_free_ports(count=20):
    used = set()
    try:
        out = subprocess.check_output(["ss", "-H", "-tuln"], text=True, timeout=5)
        for line in out.splitlines():
            m = re.search(r":(\d+)\s", line)
            if m:
                used.add(int(m.group(1)))
    except Exception:
        pass
    free = []
    for pt in range(10000, 60000, 17):
        if pt in used:
            continue
        ok = True
        for fam, kind in ((socket.AF_INET, socket.SOCK_STREAM), (socket.AF_INET, socket.SOCK_DGRAM)):
            try:
                s = socket.socket(fam, kind)
                s.bind(("0.0.0.0", pt))
                s.close()
            except OSError:
                ok = False
                break
        if ok:
            free.append(pt)
            if len(free) >= count:
                break
    return free


def run_installer(args):
    with STATE_LOCK:
        if STATE["running"]:
            return False
        STATE["running"] = True
        STATE["output"] = ""
        STATE["exit_code"] = None

    def worker():
        cmd = ["bash", INSTALLER, "--yes"] + args
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                with STATE_LOCK:
                    STATE["output"] += line
            proc.wait()
            with STATE_LOCK:
                STATE["exit_code"] = proc.returncode
        except Exception as e:
            with STATE_LOCK:
                STATE["output"] += f"\n[ERROR] {e}\n"
                STATE["exit_code"] = -1
        finally:
            with STATE_LOCK:
                STATE["running"] = False

    threading.Thread(target=worker, daemon=True).start()
    return True


HTML = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Void Pro-Config | پنل پاسارگارد</title>
<style>
  :root {
    --bg: #0b0f19;
    --card: #121826;
    --border: #232d42;
    --text: #e6edf7;
    --muted: #8b9bb4;
    --accent: #38bdf8;
    --ok: #22c55e;
    --err: #ef4444;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: var(--bg); color: var(--text); padding: 24px 16px; line-height: 1.6; }
  .wrap { max-width: 920px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; flex-wrap: wrap; gap: 12px; }
  h1 { font-size: 22px; color: var(--accent); }
  .sub { color: var(--muted); font-size: 13px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; margin-bottom: 16px; }
  .card h2 { font-size: 15px; margin-bottom: 12px; color: #fff; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
  label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }
  input[type=text], input[type=number] {
    width: 100%; background: #0b0f19; border: 1px solid var(--border); color: var(--text);
    padding: 9px 11px; border-radius: 8px; font-size: 13px; direction: ltr; text-align: left;
  }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip {
    display: inline-flex; align-items: center; gap: 6px; background: #0b0f19;
    border: 1px solid var(--border); padding: 6px 10px; border-radius: 8px; font-size: 13px; cursor: pointer;
  }
  .chip input { accent-color: var(--accent); }
  .btn {
    background: var(--accent); color: #05111a; border: none; padding: 10px 18px;
    border-radius: 9px; font-weight: 700; font-size: 13px; cursor: pointer;
  }
  .btn.secondary { background: #1e293b; color: var(--text); border: 1px solid var(--border); }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .ports { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; direction: ltr; }
  .port-badge { background: rgba(56,189,248,0.12); color: var(--accent); border: 1px solid rgba(56,189,248,0.3); padding: 3px 9px; border-radius: 6px; font-size: 12px; font-family: monospace; }
  pre {
    background: #06090f; border: 1px solid var(--border); border-radius: 10px; padding: 12px;
    min-height: 200px; max-height: 420px; overflow: auto; font-size: 12px; direction: ltr; text-align: left;
    white-space: pre-wrap; color: #d1e3f8;
  }
  .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
  .status { font-size: 13px; font-weight: 600; }
  .status.ok { color: var(--ok); }
  .status.err { color: var(--err); }
  .tabs { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
  .tab { background: var(--card); color: var(--muted); border: 1px solid var(--border); padding: 9px 16px; border-radius: 10px; cursor: pointer; font-size: 13px; font-weight: 600; }
  .tab.active { background: rgba(56,189,248,0.14); color: var(--accent); border-color: var(--accent); }
  .hidden { display: none; }
  select {
    width: 100%; background: #0b0f19; border: 1px solid var(--border); color: var(--text);
    padding: 9px 11px; border-radius: 8px; font-size: 13px;
  }
  .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .stat { background: #0b0f19; border: 1px solid var(--border); border-radius: 10px; padding: 10px; text-align: center; }
  .stat .num { font-size: 20px; font-weight: 800; color: var(--accent); }
  .stat .lbl { font-size: 11px; color: var(--muted); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; direction: ltr; text-align: left; }
  th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; background: #0b0f19; position: sticky; top: 0; }
  .tbl-wrap { max-height: 420px; overflow: auto; border: 1px solid var(--border); border-radius: 10px; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
  .badge.OK { background: rgba(34,197,94,0.15); color: #22c55e; }
  .badge.WARN { background: rgba(234,179,8,0.15); color: #eab308; }
  .badge.HIJACKED { background: rgba(239,68,68,0.22); color: #f87171; }
  .badge.FAIL { background: rgba(148,163,184,0.14); color: #94a3b8; }
  .bar { width: 64px; height: 6px; background: #1e293b; border-radius: 4px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }
  .bar > i { display: block; height: 100%; background: var(--accent); }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Void Pro-Config &amp; Config-Gen</h1>
      <div class="sub">نصاب افزایشی و کانفیگ‌ساز مستقل نت ملی (ArvanCDN + Spoofing + Resolver)</div>
    </div>
    <div class="row">
      <button class="btn secondary" onclick="applyNationalPreset()">🇮🇷 پیش‌تنظیم نت ملی (Arvan + Spoof)</button>
      <button class="btn secondary" onclick="scanPorts()">اسکن ۲۰ پورت آزاد</button>
    </div>
  </header>

  <div class="tabs">
    <button class="tab active" id="tab-btn-panel" onclick="switchTab('panel')">۱. نصب روی پنل پاسارگارد</button>
    <button class="tab" id="tab-btn-gen" onclick="switchTab('gen')">۲. کانفیگ‌ساز مستقل (Void Config-Gen)</button>
    <button class="tab" id="tab-btn-scan" onclick="switchTab('scan')">۳. اسکنر پیشرفته (سبک WhiteDNS)</button>
  </div>

  <div id="tab-panel">

  <div class="card">
    <h2>۱. اطلاعات اتصال به پنل PasarGuard</h2>
    <div class="grid">
      <div>
        <label>آدرس پنل (اختیاری)</label>
        <input id="panel" type="text" placeholder="https://panel.example.com:8000">
      </div>
      <div>
        <label>توکن ادمین (Bearer Token)</label>
        <input id="token" type="text" placeholder="Admin JWT Token">
      </div>
      <div>
        <label>دامنه‌ی مستقیم (ابر خاکستری)</label>
        <input id="domain" type="text" placeholder="direct.example.com">
      </div>
      <div>
        <label>دامنه‌ی CDN (ArvanCDN یا Cloudflare)</label>
        <input id="cdn" type="text" placeholder="arvan.example.com / cdn.example.com">
      </div>
      <div>
        <label>نام کاربری جدید (اختیاری)</label>
        <input id="email" type="text" placeholder="pro-user">
      </div>
      <div>
        <label>تعداد آی‌پی تمیز (Arvan / CF)</label>
        <input id="clean" type="number" min="0" max="30" value="20">
      </div>
    </div>
  </div>

  <div class="card">
    <h2>۲. تنظیمات نت ملی، SNI/Host Spoofing و ریسالور (DNS)</h2>
    <div style="margin-bottom: 12px;">
      <label class="chip">
        <input id="national" type="checkbox">
        فعال‌سازی حالت نت ملی (پشتیبانی از ArvanCDN، گواهی Origin خودکار، ریسالور داخلی و تست نت ملی)
      </label>
    </div>
    <div class="grid">
      <div>
        <label>دامنه‌های Spoofing برای SNI و HTTP Host (جداشده با کاما)</label>
        <input id="sni" type="text" placeholder="snapp.ir,www.varzesh3.com,www.digikala.com,www.aparat.com">
        <div class="chips" style="margin-top: 8px;">
          <span class="chip" onclick="addSni('snapp.ir')">+ snapp.ir</span>
          <span class="chip" onclick="addSni('app.snapp.taxi')">+ app.snapp.taxi</span>
          <span class="chip" onclick="addSni('www.varzesh3.com')">+ varzesh3.com</span>
          <span class="chip" onclick="addSni('www.digikala.com')">+ digikala.com</span>
          <span class="chip" onclick="addSni('www.aparat.com')">+ aparat.com</span>
          <span class="chip" onclick="addSni('divar.ir')">+ divar.ir</span>
        </div>
      </div>
      <div>
        <label>ریسالورهای DNS (جداشده با کاما)</label>
        <input id="resolver" type="text" placeholder="178.22.122.100,185.51.200.2,78.157.42.100,10.202.10.202">
        <div class="chips" style="margin-top: 8px;">
          <span class="chip" onclick="setResolver('178.22.122.100,185.51.200.2')">شکن (Shecan)</span>
          <span class="chip" onclick="setResolver('78.157.42.100,78.157.42.101')">الکترو (Electro)</span>
          <span class="chip" onclick="setResolver('10.202.10.10,10.202.10.11')">رادار (Radar)</span>
          <span class="chip" onclick="setResolver('178.22.122.100,185.51.200.2,78.157.42.100,10.202.10.202')">ترکیبی نت ملی</span>
        </div>
        <div class="row" style="margin-top: 8px;">
          <button class="btn secondary" onclick="applyResolverToPanel()">اعمال مستقیم ریسالور روی پنل پاسارگارد</button>
          <span id="res-status" class="status"></span>
        </div>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>۳. انتخاب کانفیگ‌ها</h2>
    <div class="chips" id="cfg-list">
      <label class="chip"><input type="checkbox" value="rv" checked> Reality Vision</label>
      <label class="chip"><input type="checkbox" value="rx" checked> Reality XHTTP</label>
      <label class="chip"><input type="checkbox" value="rg" checked> Reality gRPC</label>
      <label class="chip"><input type="checkbox" value="sp"> 🎭 HTTP Spoof (Snapp/Varzesh3)</label>
      <label class="chip"><input type="checkbox" value="tv" checked> TLS Vision</label>
      <label class="chip"><input type="checkbox" value="tx" checked> TLS/CDN XHTTP</label>
      <label class="chip"><input type="checkbox" value="ws" checked> CDN WS (Arvan/CF)</label>
      <label class="chip"><input type="checkbox" value="hu" checked> CDN HTTPUpgrade</label>
      <label class="chip"><input type="checkbox" value="hy" checked> Hysteria2</label>
      <label class="chip"><input type="checkbox" value="pq" checked> PQ Sudoku</label>
    </div>
    <div id="ports-box" class="ports"></div>
  </div>

  <div class="card">
    <div class="row" style="margin-bottom: 12px;">
      <button id="run-btn" class="btn" onclick="startInstall()">اجرا، نصب و بنچمارک</button>
      <button class="btn secondary" onclick="startInstall(true)">تست خشک (Dry Run)</button>
      <span id="status" class="status"></span>
    </div>
    <pre id="out">خروجی اجرای اسکریپت اینجا نمایش داده می‌شود...</pre>
  </div>
  </div><!-- /tab-panel -->

  <div id="tab-gen" class="hidden">
    <div class="card">
      <h2>ساخت سریع کانفیگ بدون دست زدن به پنل (URI + Xray JSON)</h2>
      <div class="grid">
        <div>
          <label>حالت تولید</label>
          <input id="cg-mode" type="text" value="national" placeholder="national | cdn | reality | spoof | hy2 | all">
        </div>
        <div>
          <label>آدرس سرور یا دامنه</label>
          <input id="cg-addr" type="text" placeholder="arvan.example.com یا 1.2.3.4">
        </div>
        <div>
          <label>دامنه Host / SNI برای CDN</label>
          <input id="cg-cdn" type="text" placeholder="arvan.example.com">
        </div>
        <div>
          <label>پورت</label>
          <input id="cg-port" type="number" value="443">
        </div>
        <div>
          <label>UUID (خالی = تصادفی)</label>
          <input id="cg-uuid" type="text" placeholder="auto-generated">
        </div>
        <div>
          <label>تعداد آی‌پی تمیز (Arvan / CF)</label>
          <input id="cg-clean" type="number" min="0" max="20" value="5">
        </div>
        <div>
          <label>کلید عمومی REALITY (اختیاری)</label>
          <input id="cg-pbk" type="text" placeholder="pbk...">
        </div>
        <div>
          <label>Short ID (اختیاری)</label>
          <input id="cg-sid" type="text" placeholder="auto-generated">
        </div>
      </div>
      <div class="row" style="margin-top: 12px;">
        <button class="btn" onclick="genConfigs('uri')">تولید لینک‌های URI</button>
        <button class="btn secondary" onclick="genConfigs('json')">تولید Xray JSON (با Fragment و DNS)</button>
        <button class="btn secondary" onclick="copyGen()">کپی خروجی</button>
        <span id="cg-status" class="status"></span>
      </div>
    </div>
    <div class="card">
      <pre id="cg-out">برای تولید کانفیگ، دکمه‌ی بالا را بزنید...</pre>
    </div>
  </div><!-- /tab-gen -->

  <div id="tab-scan" class="hidden">
    <div class="card">
      <h2>اسکنر چندپروتکلی هم‌زمان (DNS Hijack Check + Arvan/CF CIDR + SNI TLS 1.3)</h2>
      <div class="grid">
        <div>
          <label>نوع اسکن</label>
          <select id="sc-mode">
            <option value="dns">DNS Resolver (UDP / TCP / DoT / DoH + تشخیص Hijack)</option>
            <option value="ip">Clean IP / CIDR (ArvanCDN / Cloudflare)</option>
            <option value="sni">SNI / TLS 1.3 + ALPN h2 (مناسب REALITY)</option>
          </select>
        </div>
        <div>
          <label>اهداف سفارشی (خالی = لیست پیش‌فرض)</label>
          <input id="sc-targets" type="text" placeholder="185.143.232.0/28 یا 178.22.122.100,1.1.1.1">
        </div>
        <div>
          <label>SNI (برای اسکن IP)</label>
          <input id="sc-sni" type="text" placeholder="arvan.example.com">
        </div>
        <div>
          <label>پورت</label>
          <input id="sc-port" type="number" value="443">
        </div>
        <div>
          <label>تعداد Thread هم‌زمان</label>
          <input id="sc-workers" type="number" min="1" max="64" value="24">
        </div>
        <div>
          <label>حداکثر تعداد هدف (CIDR)</label>
          <input id="sc-limit" type="number" min="1" max="256" value="64">
        </div>
      </div>
      <div class="row" style="margin-top: 12px;">
        <button id="sc-btn" class="btn" onclick="runScanner()">شروع اسکن پیشرفته</button>
        <button class="btn secondary" onclick="copyBestScan()">کپی بهترین‌ها</button>
        <button class="btn secondary" onclick="applyBestDns()">ارسال بهترین DNSها به تب پنل</button>
        <button class="btn secondary" onclick="exportScan('csv')">CSV</button>
        <button class="btn secondary" onclick="exportScan('json')">JSON</button>
        <button class="btn secondary" onclick="exportScan('txt')">TXT</button>
        <span id="sc-status" class="status"></span>
      </div>
    </div>

    <div class="card">
      <div class="stats">
        <div class="stat"><div class="num" id="st-total">0</div><div class="lbl">کل نتایج</div></div>
        <div class="stat"><div class="num" id="st-ok" style="color:#22c55e;">0</div><div class="lbl">سالم (OK)</div></div>
        <div class="stat"><div class="num" id="st-bad" style="color:#f87171;">0</div><div class="lbl">Hijacked / Warn</div></div>
        <div class="stat"><div class="num" id="st-fail" style="color:#94a3b8;">0</div><div class="lbl">ناموفق</div></div>
      </div>
      <div class="tbl-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Status</th>
              <th>Score</th>
              <th>Target</th>
              <th>Best (ms)</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody id="sc-body">
            <tr><td colspan="6" style="text-align:center;color:#8b9bb4;padding:24px;">هنوز اسکنی اجرا نشده است.</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div><!-- /tab-scan -->
</div>

<script>
let timer = null;
let lastScanResults = [];

function switchTab(name) {
  for (const t of ['panel', 'gen', 'scan']) {
    document.getElementById('tab-' + t).classList.toggle('hidden', name !== t);
    document.getElementById('tab-btn-' + t).classList.toggle('active', name === t);
  }
}

async function runScanner() {
  const btn = document.getElementById('sc-btn');
  const st = document.getElementById('sc-status');
  btn.disabled = true;
  st.textContent = 'در حال اسکن هم‌زمان...';
  st.className = 'status';
  const payload = {
    mode: document.getElementById('sc-mode').value,
    targets: document.getElementById('sc-targets').value.trim(),
    sni: document.getElementById('sc-sni').value.trim(),
    port: parseInt(document.getElementById('sc-port').value || '443', 10),
    workers: parseInt(document.getElementById('sc-workers').value || '24', 10),
    limit: parseInt(document.getElementById('sc-limit').value || '64', 10)
  };
  try {
    const r = await fetch('/api/scan', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
    const d = await r.json();
    lastScanResults = d.results || [];
    renderScan(lastScanResults);
    st.textContent = `اسکن کامل شد (${lastScanResults.length} مورد)`;
    st.className = 'status ok';
  } catch (e) {
    st.textContent = 'خطا در اسکن: ' + e;
    st.className = 'status err';
  } finally {
    btn.disabled = false;
  }
}

function renderScan(rows) {
  const ok = rows.filter(x => x.status === 'OK').length;
  const bad = rows.filter(x => x.status === 'HIJACKED' || x.status === 'WARN').length;
  const fail = rows.filter(x => x.status === 'FAIL').length;
  document.getElementById('st-total').textContent = rows.length;
  document.getElementById('st-ok').textContent = ok;
  document.getElementById('st-bad').textContent = bad;
  document.getElementById('st-fail').textContent = fail;
  const tb = document.getElementById('sc-body');
  if (!rows.length) {
    tb.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#8b9bb4;">نتیجه‌ای یافت نشد.</td></tr>';
    return;
  }
  tb.innerHTML = rows.map((r, i) => {
    const ms = r.best_ms >= 0 ? r.best_ms + ' ms' : '-';
    let det = '';
    if (r.type === 'dns' || r.type === 'doh') {
      det = `UDP:${r.udp_ms>=0?r.udp_ms+'ms':'-'} TCP:${r.tcp_ms>=0?r.tcp_ms+'ms':'-'} DoT/H:${r.dot_ms>=0?r.dot_ms+'ms':'-'}` + (r.resolved ? ` → ${r.resolved}` : '');
    } else {
      det = `${r.tls || '-'} / ${r.alpn || '-'}`;
    }
    return `<tr>
      <td>${i + 1}</td>
      <td><span class="badge ${r.status}">${r.status}</span></td>
      <td><span class="bar"><i style="width:${r.score}%"></i></span>${r.score}</td>
      <td style="font-family:monospace;">${r.target}</td>
      <td>${ms}</td>
      <td style="color:#8b9bb4;font-size:11px;">${det}</td>
    </tr>`;
  }).join('');
}

function copyBestScan() {
  const best = lastScanResults.filter(r => r.status === 'OK').slice(0, 10).map(r => r.target).join('\n');
  if (!best) return;
  navigator.clipboard.writeText(best).then(() => {
    const st = document.getElementById('sc-status');
    st.textContent = '۱۰ نتیجه‌ی برتر کپی شد ✓';
    st.className = 'status ok';
  });
}

function applyBestDns() {
  const best = lastScanResults.filter(r => r.type === 'dns' && r.status === 'OK' && !r.hijacked).slice(0, 4).map(r => r.target);
  if (!best.length) { alert('ابتدا اسکن DNS انجام دهید.'); return; }
  document.getElementById('resolver').value = best.join(',');
  switchTab('panel');
  const st = document.getElementById('res-status');
  st.textContent = 'بهترین ریسالورهای اسکن‌شده جایگذاری شدند ✓';
  st.className = 'status ok';
}

function exportScan(fmt) {
  if (!lastScanResults.length) return;
  let content = '', mime = 'text/plain';
  if (fmt === 'json') {
    content = JSON.stringify(lastScanResults, null, 2); mime = 'application/json';
  } else if (fmt === 'csv') {
    const keys = Object.keys(lastScanResults[0]);
    content = [keys.join(','), ...lastScanResults.map(r => keys.map(k => `"${String(r[k] ?? '').replace(/"/g, '""')}"`).join(','))].join('\n');
    mime = 'text/csv';
  } else {
    content = lastScanResults.map(r => `[${r.status}] score=${r.score} ${r.best_ms>=0?r.best_ms+'ms':'-'} ${r.target}`).join('\n');
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([content], { type: mime }));
  a.download = `void-scan.${fmt}`;
  a.click();
}

async function genConfigs(fmt) {
  const payload = {
    mode: document.getElementById('cg-mode').value.trim() || 'national',
    address: document.getElementById('cg-addr').value.trim(),
    cdn_host: document.getElementById('cg-cdn').value.trim(),
    port: parseInt(document.getElementById('cg-port').value || '443', 10),
    uuid: document.getElementById('cg-uuid').value.trim(),
    clean_count: parseInt(document.getElementById('cg-clean').value || '5', 10),
    pbk: document.getElementById('cg-pbk').value.trim(),
    sid: document.getElementById('cg-sid').value.trim(),
    sni: document.getElementById('sni').value.trim(),
    resolver: document.getElementById('resolver').value.trim(),
    as_json: fmt === 'json'
  };
  const r = await fetch('/api/generate', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
  const d = await r.json();
  const pre = document.getElementById('cg-out');
  const st = document.getElementById('cg-status');
  if (fmt === 'json') {
    pre.textContent = JSON.stringify(d, null, 2);
    st.textContent = `${Array.isArray(d) ? d.length : 0} پروفایل JSON ساخته شد`;
  } else {
    pre.textContent = (d.uris || []).join('\n');
    st.textContent = `${(d.uris || []).length} لینک URI ساخته شد`;
  }
  st.className = 'status ok';
}

function copyGen() {
  const txt = document.getElementById('cg-out').textContent;
  navigator.clipboard.writeText(txt).then(() => {
    const st = document.getElementById('cg-status');
    st.textContent = 'کپی شد ✓';
    st.className = 'status ok';
  });
}

function addSni(dom) {
  const el = document.getElementById('sni');
  const parts = el.value.split(',').map(s => s.trim()).filter(Boolean);
  if (!parts.includes(dom)) parts.push(dom);
  el.value = parts.join(',');
}

function setResolver(val) {
  document.getElementById('resolver').value = val;
}

async function applyResolverToPanel() {
  const st = document.getElementById('res-status');
  st.textContent = 'در حال ارسال به پنل...';
  st.className = 'status';
  const payload = {
    panel: document.getElementById('panel').value.trim(),
    token: document.getElementById('token').value.trim(),
    resolver: document.getElementById('resolver').value.trim(),
    national: document.getElementById('national').checked
  };
  const r = await fetch('/api/apply-resolver', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
  const d = await r.json();
  st.textContent = d.message || (d.ok ? 'اعمال شد ✓' : 'خطا');
  st.className = 'status ' + (d.ok ? 'ok' : 'err');
}

function applyNationalPreset() {
  document.getElementById('national').checked = true;
  document.getElementById('sni').value = 'snapp.ir,www.varzesh3.com,www.digikala.com,www.aparat.com';
  document.getElementById('resolver').value = '178.22.122.100,185.51.200.2,78.157.42.100,10.202.10.202';
  document.getElementById('clean').value = '10';
  const keep = new Set(['rv', 'rx', 'sp', 'ws', 'hu', 'tx']);
  document.querySelectorAll('#cfg-list input').forEach(el => { el.checked = keep.has(el.value); });
  const st = document.getElementById('status');
  st.textContent = 'پیش‌تنظیم نت ملی فعال شد (ArvanCDN + Spoofing Snapp/Varzesh3 + Resolver)';
  st.className = 'status ok';
}

async function scanPorts() {
  const box = document.getElementById('ports-box');
  box.innerHTML = '<span class="sub">در حال اسکن پورت‌ها...</span>';
  const r = await fetch('/api/scan-ports');
  const d = await r.json();
  box.innerHTML = d.ports.map(p => `<span class="port-badge">${p}</span>`).join('');
}

async function startInstall(dryRun = false) {
  const configs = Array.from(document.querySelectorAll('#cfg-list input:checked')).map(el => el.value).join(',');
  if (!configs) { alert('حداقل یک کانفیگ انتخاب کنید.'); return; }
  const payload = {
    panel: document.getElementById('panel').value.trim(),
    token: document.getElementById('token').value.trim(),
    domain: document.getElementById('domain').value.trim(),
    cdn: document.getElementById('cdn').value.trim(),
    email: document.getElementById('email').value.trim(),
    clean: document.getElementById('clean').value.trim(),
    sni: document.getElementById('sni').value.trim(),
    resolver: document.getElementById('resolver').value.trim(),
    national: document.getElementById('national').checked,
    configs,
    dry_run: dryRun
  };
  document.getElementById('run-btn').disabled = true;
  document.getElementById('status').textContent = 'در حال اجرا...';
  document.getElementById('status').className = 'status';
  await fetch('/api/run', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
  if (timer) clearInterval(timer);
  timer = setInterval(poll, 1500);
  poll();
}

async function poll() {
  const r = await fetch('/api/status');
  const d = await r.json();
  const pre = document.getElementById('out');
  pre.textContent = d.output || 'در انتظار خروجی...';
  pre.scrollTop = pre.scrollHeight;
  if (!d.running) {
    clearInterval(timer);
    document.getElementById('run-btn').disabled = false;
    const st = document.getElementById('status');
    if (d.exit_code === 0) {
      st.textContent = 'با موفقیت انجام شد ✓';
      st.className = 'status ok';
    } else if (d.exit_code !== null) {
      st.textContent = `پایان با خطا (کد ${d.exit_code})`;
      st.className = 'status err';
    }
  }
}
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/scan-ports":
            self._json(200, {"ports": scan_free_ports(20)})
        elif self.path == "/api/status":
            with STATE_LOCK:
                self._json(200, dict(STATE))
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(ln).decode("utf-8") or "{}")
        if self.path == "/api/scan":
            results = scanner.run_scan(
                mode=str(data.get("mode") or "dns"),
                targets=[x.strip() for x in str(data.get("targets") or "").split(",") if x.strip()],
                sni=str(data.get("sni") or "").strip(),
                port=int(data.get("port") or 443),
                workers=max(1, min(64, int(data.get("workers") or 24))),
                limit=max(1, min(256, int(data.get("limit") or 64))),
            )
            self._json(200, {"results": results})
            return
        if self.path == "/api/apply-resolver":
            panel = str(data.get("panel") or "").strip().rstrip("/")
            token = str(data.get("token") or "").strip()
            resolvers = [x.strip() for x in str(data.get("resolver") or "").split(",") if x.strip()]
            national = bool(data.get("national"))
            if not panel or not token:
                self._json(400, {"ok": False, "message": "آدرس پنل و توکن ادمین الزامی است."})
                return
            if not resolvers:
                resolvers = ["178.22.122.100", "185.51.200.2", "78.157.42.100", "10.202.10.202"]
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            try:
                req = urllib.request.Request(f"{panel}/api/core/config", headers=headers, method="GET")
                with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
                    cfg = json.loads(resp.read().decode("utf-8"))
                dns_servers = [{"address": resolvers[0], "domains": ["geosite:category-ir"]}] + resolvers
                if not national:
                    dns_servers += ["1.1.1.1", "8.8.8.8"]
                dns_cfg = dict(cfg.get("dns") or {})
                dns_cfg["servers"] = dns_servers
                dns_cfg.setdefault("queryStrategy", "UseIPv4")
                cfg["dns"] = dns_cfg
                body = json.dumps(cfg).encode("utf-8")
                put_req = urllib.request.Request(f"{panel}/api/core/config", data=body, headers=headers, method="PUT")
                with urllib.request.urlopen(put_req, context=ctx, timeout=20):
                    pass
                self._json(200, {"ok": True, "message": f"ریسالورها ({', '.join(resolvers)}) روی پنل اعمال شدند ✓"})
            except Exception as e:
                self._json(500, {"ok": False, "message": f"خطا در ارتباط با پنل: {e}"})
            return
        if self.path == "/api/generate":
            res = config_gen.generate_configs(
                mode=str(data.get("mode") or "national"),
                address=str(data.get("address") or ""),
                port=int(data.get("port") or 443),
                uid=str(data.get("uuid") or ""),
                cdn_host=str(data.get("cdn_host") or ""),
                snis=[x.strip() for x in str(data.get("sni") or "").split(",") if x.strip()],
                resolvers=[x.strip() for x in str(data.get("resolver") or "").split(",") if x.strip()],
                pbk=str(data.get("pbk") or ""),
                sid=str(data.get("sid") or ""),
                clean_count=max(0, min(20, int(data.get("clean_count") or 0))),
                as_json=bool(data.get("as_json")),
            )
            self._json(200, res)
            return
        if self.path != "/api/run":
            self._json(404, {"error": "not found"})
            return
        args = ["--ports", "auto"]
        for k in ("panel", "token", "domain", "cdn", "email", "clean", "configs", "sni", "resolver"):
            v = str(data.get(k, "")).strip()
            if v:
                args += [f"--{k}", v]
        if data.get("national"):
            args.append("--national")
        if data.get("dry_run"):
            args.append("--dry-run")
        started = run_installer(args)
        self._json(200 if started else 409, {"started": started})


def main():
    p = argparse.ArgumentParser(description="void-pro-config Web Panel")
    p.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p.add_argument("--port", type=int, default=8095, help="Bind port (default: 8095)")
    a = p.parse_args()
    srv = HTTPServer((a.host, a.port), Handler)
    print(f"void-pro-config web panel running at http://{a.host}:{a.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
