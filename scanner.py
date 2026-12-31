#!/usr/bin/env python3
"""
void-pro-config Advanced Scanner (WhiteDNS-style, zero external dependencies)
Concurrent multi-protocol scanner for:
  1. DNS Resolvers (UDP, TCP, DoT/853, DoH) with hijack/poisoning detection & scoring
  2. Clean IPs & CIDR ranges (ArvanCDN / Cloudflare) with TCP + TLS SNI latency
  3. SNI / TLS 1.3 + ALPN h2 behavior checks (snapp.ir, varzesh3.com, ...)

Examples:
    python3 scanner.py dns
    python3 scanner.py dns --targets 178.22.122.100,185.51.200.2,1.1.1.1,8.8.8.8 --format json
    python3 scanner.py ip --targets 185.143.232.0/28 --sni arvan.example.com --format csv -o arvan.csv
    python3 scanner.py sni --targets snapp.ir,www.varzesh3.com,www.digikala.com,dl.google.com
"""
import argparse
import concurrent.futures
import csv
import io
import ipaddress
import json
import os
import random
import socket
import ssl
import struct
import sys
import time
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_RESOLVERS = [
    "178.22.122.100",  # Shecan 1
    "185.51.200.2",    # Shecan 2
    "78.157.42.100",   # Electro 1
    "78.157.42.101",   # Electro 2
    "10.202.10.10",    # Radar 1
    "10.202.10.11",    # Radar 2
    "10.202.10.202",   # 403.online 1
    "10.202.10.102",   # 403.online 2
    "1.1.1.1",         # Cloudflare 1
    "1.0.0.1",         # Cloudflare 2
    "8.8.8.8",         # Google 1
    "8.8.4.4",         # Google 2
    "9.9.9.9",         # Quad9
    "94.140.14.14",    # AdGuard
]

DEFAULT_DOH_URLS = [
    "https://cloudflare-dns.com/dns-query",
    "https://dns.google/dns-query",
    "https://free.shecan.ir/dns-query",
]

DEFAULT_SNIS = [
    "www.varzesh3.com",
    "snapp.ir",
    "app.snapp.taxi",
    "www.digikala.com",
    "www.aparat.com",
    "divar.ir",
    "www.filimo.com",
    "dl.google.com",
    "addons.mozilla.org",
    "www.samsung.com",
    "www.nvidia.com",
]

HIJACK_IPS = {
    "10.10.34.34",
    "10.10.34.35",
    "10.10.34.36",
}


def build_dns_query(domain):
    tid = random.randint(0, 65535)
    header = struct.pack("!HHHHHH", tid, 0x0100, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode("ascii") for p in domain.strip(".").split(".")) + b"\x00"
    question = qname + struct.pack("!HH", 1, 1)  # A, IN
    return tid, header + question


def parse_dns_a_records(data):
    """Extract IPv4 A records from a DNS wire response."""
    if len(data) < 12:
        return 0, []
    _, flags, qdcount, ancount, _, _ = struct.unpack("!HHHHHH", data[:12])
    rcode = flags & 0x0F
    off = 12

    def skip_name(pos):
        while pos < len(data):
            ln = data[pos]
            if ln == 0:
                return pos + 1
            if (ln & 0xC0) == 0xC0:
                return pos + 2
            pos += 1 + ln
        return pos

    for _ in range(qdcount):
        off = skip_name(off) + 4

    ips = []
    for _ in range(ancount):
        if off >= len(data):
            break
        off = skip_name(off)
        if off + 10 > len(data):
            break
        rtype, _, _, rdlen = struct.unpack("!HHIH", data[off : off + 10])
        off += 10
        if rtype == 1 and rdlen == 4 and off + 4 <= len(data):
            ips.append(socket.inet_ntoa(data[off : off + 4]))
        off += rdlen
    return rcode, ips


def _dns_udp(server, domain, timeout):
    _, q = build_dns_query(domain)
    t0 = time.perf_counter()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(q, (server, 53))
        data, _ = s.recvfrom(4096)
        ms = int((time.perf_counter() - t0) * 1000)
        rcode, ips = parse_dns_a_records(data)
        return rcode == 0, ms, ips
    except Exception:
        return False, -1, []
    finally:
        s.close()


def _dns_tcp(server, domain, timeout):
    _, q = build_dns_query(domain)
    pkt = struct.pack("!H", len(q)) + q
    t0 = time.perf_counter()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((server, 53))
        s.sendall(pkt)
        ln_raw = s.recv(2)
        if len(ln_raw) < 2:
            return False, -1, []
        ln = struct.unpack("!H", ln_raw)[0]
        data = b""
        while len(data) < ln:
            chunk = s.recv(ln - len(data))
            if not chunk:
                break
            data += chunk
        ms = int((time.perf_counter() - t0) * 1000)
        rcode, ips = parse_dns_a_records(data)
        return rcode == 0, ms, ips
    except Exception:
        return False, -1, []
    finally:
        s.close()


def _dns_dot(server, timeout):
    t0 = time.perf_counter()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw.settimeout(timeout)
    try:
        raw.connect((server, 853))
        tls = ctx.wrap_socket(raw, server_hostname=server)
        ms = int((time.perf_counter() - t0) * 1000)
        tls.close()
        return True, ms
    except Exception:
        try:
            raw.close()
        except Exception:
            pass
        return False, -1


def test_resolver(server, domain="example.com", timeout=2.5):
    udp_ok, udp_ms, udp_ips = _dns_udp(server, domain, timeout)
    tcp_ok, tcp_ms, _ = _dns_tcp(server, domain, timeout)
    dot_ok, dot_ms = _dns_dot(server, timeout=min(timeout, 2.0))

    hijacked = any(ip in HIJACK_IPS for ip in udp_ips)
    ok = udp_ok or tcp_ok or dot_ok
    best_ms = min([m for m in (udp_ms, tcp_ms, dot_ms) if m >= 0], default=-1)

    score = 0
    if ok and not hijacked:
        if udp_ok:
            score += 40
        if tcp_ok:
            score += 20
        if dot_ok:
            score += 15
        if best_ms >= 0:
            score += max(0, 25 - int(best_ms / 15))
    elif hijacked:
        score = 0

    status = "HIJACKED" if hijacked else ("OK" if ok else "FAIL")
    return {
        "target": server,
        "type": "dns",
        "status": status,
        "score": min(100, score),
        "udp_ms": udp_ms,
        "tcp_ms": tcp_ms,
        "dot_ms": dot_ms,
        "hijacked": hijacked,
        "resolved": ",".join(udp_ips[:3]),
        "best_ms": best_ms,
    }


def test_doh(url, timeout=3.0):
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(
            f"{url}?name=example.com&type=A",
            headers={"Accept": "application/dns-json", "User-Agent": "void-scanner/1.0"},
        )
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8", errors="ignore"))
            ms = int((time.perf_counter() - t0) * 1000)
            answers = [a.get("data", "") for a in body.get("Answer", []) if a.get("type") == 1]
            hijacked = any(ip in HIJACK_IPS for ip in answers)
            ok = body.get("Status") == 0
            score = 0 if (not ok or hijacked) else max(10, 100 - int(ms / 12))
            return {
                "target": url,
                "type": "doh",
                "status": "HIJACKED" if hijacked else ("OK" if ok else "FAIL"),
                "score": min(100, score),
                "udp_ms": -1,
                "tcp_ms": -1,
                "dot_ms": ms if ok else -1,
                "hijacked": hijacked,
                "resolved": ",".join(answers[:3]),
                "best_ms": ms if ok else -1,
            }
    except Exception:
        return {
            "target": url,
            "type": "doh",
            "status": "FAIL",
            "score": 0,
            "udp_ms": -1,
            "tcp_ms": -1,
            "dot_ms": -1,
            "hijacked": False,
            "resolved": "",
            "best_ms": -1,
        }


def test_ip(ip, sni="", port=443, timeout=2.5):
    t0 = time.perf_counter()
    raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw.settimeout(timeout)
    try:
        raw.connect((ip, port))
        tcp_ms = int((time.perf_counter() - t0) * 1000)
        tls_ms = -1
        tls_ver = ""
        alpn = ""
        if port in (443, 8443, 2053, 2083, 2087, 2096):
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            try:
                ctx.set_alpn_protocols(["h2", "http/1.1"])
            except Exception:
                pass
            t1 = time.perf_counter()
            tls = ctx.wrap_socket(raw, server_hostname=sni or ip)
            tls_ms = int((time.perf_counter() - t1) * 1000)
            tls_ver = tls.version() or ""
            alpn = tls.selected_alpn_protocol() or ""
            tls.close()
        else:
            raw.close()
        total_ms = tcp_ms + (tls_ms if tls_ms >= 0 else 0)
        score = max(10, 100 - int(total_ms / 10))
        if tls_ver == "TLSv1.3":
            score = min(100, score + 10)
        return {
            "target": ip,
            "type": "ip",
            "status": "OK",
            "score": score,
            "tcp_ms": tcp_ms,
            "tls_ms": tls_ms,
            "best_ms": total_ms,
            "tls": tls_ver,
            "alpn": alpn,
        }
    except Exception:
        try:
            raw.close()
        except Exception:
            pass
        return {
            "target": ip,
            "type": "ip",
            "status": "FAIL",
            "score": 0,
            "tcp_ms": -1,
            "tls_ms": -1,
            "best_ms": -1,
            "tls": "",
            "alpn": "",
        }


def test_sni(domain, port=443, timeout=3.0):
    t0 = time.perf_counter()
    raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw.settimeout(timeout)
    try:
        raw.connect((domain, port))
        ctx = ssl.create_default_context()
        try:
            ctx.set_alpn_protocols(["h2", "http/1.1"])
        except Exception:
            pass
        tls = ctx.wrap_socket(raw, server_hostname=domain)
        ms = int((time.perf_counter() - t0) * 1000)
        tls_ver = tls.version() or ""
        alpn = tls.selected_alpn_protocol() or ""
        tls.close()
        is_reality_ready = (tls_ver == "TLSv1.3" and alpn == "h2")
        score = (70 if is_reality_ready else 40) + max(0, 30 - int(ms / 20))
        return {
            "target": domain,
            "type": "sni",
            "status": "OK" if is_reality_ready else "WARN",
            "score": min(100, score),
            "best_ms": ms,
            "tls": tls_ver,
            "alpn": alpn,
            "reality_ready": is_reality_ready,
        }
    except Exception:
        try:
            raw.close()
        except Exception:
            pass
        return {
            "target": domain,
            "type": "sni",
            "status": "FAIL",
            "score": 0,
            "best_ms": -1,
            "tls": "",
            "alpn": "",
            "reality_ready": False,
        }


def expand_targets(raw_targets, limit=256):
    out = []
    for item in raw_targets:
        item = item.strip()
        if not item:
            continue
        if "/" in item:
            try:
                net = ipaddress.ip_network(item, strict=False)
                for ip in net.hosts():
                    out.append(str(ip))
                    if len(out) >= limit:
                        return out
            except ValueError:
                out.append(item)
        else:
            out.append(item)
        if len(out) >= limit:
            break
    return out


def load_file_ips(filename):
    path = os.path.join(SCRIPT_DIR, filename)
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.split("#", 1)[0].strip()
            if s:
                out.append(s)
    return out


def run_scan(mode="dns", targets=None, sni="", port=443, domain="example.com", timeout=2.5, workers=24, limit=128):
    raw = [t.strip() for t in (targets or []) if t.strip()]
    if mode == "dns":
        items = raw or DEFAULT_RESOLVERS
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(lambda srv: test_resolver(srv, domain=domain, timeout=timeout), items))
        if not raw:
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                results.extend(ex.map(lambda u: test_doh(u, timeout=timeout + 1), DEFAULT_DOH_URLS))
    elif mode == "ip":
        if not raw:
            raw = load_file_ips("arvan-ips.txt") + load_file_ips("clean-ips.txt")
        items = expand_targets(raw, limit=limit)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(lambda ip: test_ip(ip, sni=sni, port=port, timeout=timeout), items))
    elif mode == "sni":
        items = raw or DEFAULT_SNIS
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(lambda d: test_sni(d, port=port, timeout=timeout), items))
    else:
        raise ValueError(f"Unknown scan mode: {mode}")

    results.sort(key=lambda r: (-r.get("score", 0), r.get("best_ms", 99999) if r.get("best_ms", -1) >= 0 else 99999))
    return results


def format_output(results, fmt="txt"):
    if fmt == "json":
        return json.dumps(results, indent=2, ensure_ascii=False)
    if fmt == "csv":
        if not results:
            return ""
        buf = io.StringIO()
        keys = list(results[0].keys())
        w = csv.DictWriter(buf, fieldnames=keys)
        w.writeheader()
        w.writerows(results)
        return buf.getvalue().strip()
    lines = []
    for r in results:
        ms = f"{r['best_ms']}ms" if r.get("best_ms", -1) >= 0 else "-"
        extra = ""
        if r["type"] in ("dns", "doh"):
            extra = f" | resolved={r.get('resolved', '')}"
        elif r["type"] in ("ip", "sni"):
            extra = f" | tls={r.get('tls', '')} alpn={r.get('alpn', '')}"
        lines.append(f"[{r['status']:8s}] score={r['score']:3d}  {ms:>6s}  {r['target']}{extra}")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="void-pro-config WhiteDNS-style Scanner")
    p.add_argument("mode", choices=["dns", "ip", "sni"], help="Scan mode: dns | ip | sni")
    p.add_argument("--targets", default="", help="Comma-separated IPs, CIDRs, or domains")
    p.add_argument("--sni", default="", help="SNI hostname for IP/TLS scans")
    p.add_argument("--port", type=int, default=443)
    p.add_argument("--domain", default="example.com", help="Probe domain for DNS checks")
    p.add_argument("--timeout", type=float, default=2.5)
    p.add_argument("--workers", type=int, default=24)
    p.add_argument("--limit", type=int, default=128)
    p.add_argument("--format", choices=["txt", "csv", "json"], default="txt")
    p.add_argument("-o", "--output", default="", help="Save results to file")
    a = p.parse_args()

    targets = [x.strip() for x in a.targets.split(",") if x.strip()]
    results = run_scan(
        mode=a.mode,
        targets=targets,
        sni=a.sni,
        port=a.port,
        domain=a.domain,
        timeout=a.timeout,
        workers=a.workers,
        limit=a.limit,
    )
    out = format_output(results, fmt=a.format)
    if a.output:
        with open(a.output, "w", encoding="utf-8", newline="\n") as f:
            f.write(out + "\n")
        print(f"Saved {len(results)} results to {a.output}")
    else:
        print(out)


if __name__ == "__main__":
    main()
