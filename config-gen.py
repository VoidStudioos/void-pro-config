#!/usr/bin/env python3
"""
void-config-gen — Standalone Config Generator (part of void-pro-config)
Zero external dependencies (Python 3 stdlib only).

Generates ready-to-import VLESS URIs (REALITY, TLS, ArvanCDN/CF WS, HTTPUpgrade,
XHTTP, HTTP Spoof), Hysteria2 URIs, and full Xray-core JSON client configs with
Fragment, Domestic DNS Resolvers, and Iranian SNI/Host Spoofing (نت ملی).

Examples:
    python3 config-gen.py --mode national --address arvan.example.com --sni snapp.ir,www.varzesh3.com
    python3 config-gen.py --mode reality --address 1.2.3.4 --port 443 --pbk <PBK> --sid <SID> --sni www.varzesh3.com
    python3 config-gen.py --mode national --address arvan.example.com --json -o client.json
"""
import argparse
import json
import os
import secrets
import sys
import urllib.parse
import uuid as uuid_mod

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_IR_SNIS = [
    "www.varzesh3.com",
    "snapp.ir",
    "app.snapp.taxi",
    "www.digikala.com",
    "www.aparat.com",
    "divar.ir",
]

DEFAULT_INTL_SNIS = [
    "dl.google.com",
    "addons.mozilla.org",
    "www.samsung.com",
    "www.nvidia.com",
]

DEFAULT_IR_RESOLVERS = [
    "178.22.122.100",
    "185.51.200.2",
    "78.157.42.100",
    "10.202.10.202",
]


def load_ip_list(filename):
    path = os.path.join(SCRIPT_DIR, filename)
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            ip = line.split("#", 1)[0].strip()
            if ip:
                out.append(ip)
    return out


def build_vless_uri(addr, port, uid, remark, params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    tag = urllib.parse.quote(remark, safe="")
    host = f"[{addr}]" if ":" in str(addr) and not str(addr).startswith("[") else str(addr)
    return f"vless://{uid}@{host}:{port}?{q}#{tag}"


def build_hy2_uri(addr, port, password, sni, remark, obfs_password=""):
    params = {"sni": sni, "insecure": "0"}
    if obfs_password:
        params["obfs"] = "salamander"
        params["obfs-password"] = obfs_password
    q = urllib.parse.urlencode(params)
    tag = urllib.parse.quote(remark, safe="")
    host = f"[{addr}]" if ":" in str(addr) and not str(addr).startswith("[") else str(addr)
    return f"hy2://{urllib.parse.quote(password)}@{host}:{port}/?{q}#{tag}"


def build_xray_json(remark, outbounds, resolvers, national=False, fragment=True):
    dns_servers = []
    if resolvers:
        dns_servers.append({"address": resolvers[0], "domains": ["geosite:category-ir"]})
        dns_servers.extend(resolvers)
    if not national:
        dns_servers.extend(["1.1.1.1", "8.8.8.8"])

    if fragment:
        outbounds = list(outbounds) + [
            {
                "tag": "fragment",
                "protocol": "freedom",
                "settings": {
                    "fragment": {
                        "packets": "tlshello",
                        "length": "10-30",
                        "interval": "5-15",
                    }
                },
            }
        ]

    outbounds = list(outbounds) + [
        {"tag": "direct", "protocol": "freedom"},
        {"tag": "block", "protocol": "blackhole"},
    ]

    return {
        "remarks": remark,
        "log": {"loglevel": "warning"},
        "dns": {
            "servers": dns_servers or ["1.1.1.1", "8.8.8.8"],
            "queryStrategy": "UseIPv4",
        },
        "inbounds": [
            {
                "tag": "socks-in",
                "listen": "127.0.0.1",
                "port": 10808,
                "protocol": "socks",
                "settings": {"auth": "noauth", "udp": True},
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"]},
            },
            {
                "tag": "http-in",
                "listen": "127.0.0.1",
                "port": 10809,
                "protocol": "http",
            },
        ],
        "outbounds": outbounds,
        "routing": {
            "domainStrategy": "IPIfNonMatch",
            "rules": [
                {
                    "type": "field",
                    "domain": ["geosite:category-ir"],
                    "outboundTag": "direct",
                },
                {
                    "type": "field",
                    "ip": ["geoip:ir", "geoip:private"],
                    "outboundTag": "direct",
                },
            ],
        },
    }


def generate_configs(
    mode="national",
    address="",
    port=443,
    uid="",
    cdn_host="",
    path="",
    snis=None,
    resolvers=None,
    pbk="",
    sid="",
    hy2_pass="",
    hy2_obfs="",
    clean_count=5,
    fragment=True,
    as_json=False,
):
    uid = (uid or "").strip() or str(uuid_mod.uuid4())
    path = (path or "").strip() or ("/" + secrets.token_hex(5))
    if not path.startswith("/"):
        path = "/" + path
    address = (address or "").strip() or (cdn_host or "example.com")
    cdn_host = (cdn_host or "").strip() or address
    sid = (sid or "").strip() or secrets.token_hex(4)

    national = mode == "national"
    sni_list = [s.strip() for s in (snis or []) if s.strip()]
    if not sni_list:
        sni_list = DEFAULT_IR_SNIS if national else DEFAULT_INTL_SNIS

    res_list = [r.strip() for r in (resolvers or []) if r.strip()]
    if not res_list:
        res_list = DEFAULT_IR_RESOLVERS if national else ["1.1.1.1", "8.8.8.8"]

    uris = []
    json_profiles = []

    if mode in ("national", "cdn", "all"):
        # Primary CDN configs (WS / HTTPUpgrade / XHTTP)
        for net, label in (("ws", "CDN WS"), ("httpupgrade", "CDN HTTPUpgrade"), ("xhttp", "CDN XHTTP")):
            remark = f"{'ArvanCDN' if national else 'CF'} {label} · {cdn_host}"
            params = {
                "encryption": "none",
                "security": "tls",
                "type": net,
                "sni": cdn_host,
                "host": cdn_host,
                "path": path,
                "fp": "chrome",
                "alpn": "http/1.1" if net != "xhttp" else "h2,http/1.1",
            }
            if net == "xhttp":
                params["mode"] = "auto"
            uris.append(build_vless_uri(address, port, uid, remark, params))

            stream = {
                "network": net,
                "security": "tls",
                "tlsSettings": {
                    "serverName": cdn_host,
                    "fingerprint": "chrome",
                    "alpn": ["http/1.1"] if net != "xhttp" else ["h2", "http/1.1"],
                },
            }
            if net == "ws":
                stream["wsSettings"] = {"path": path, "headers": {"Host": cdn_host}}
            elif net == "httpupgrade":
                stream["httpupgradeSettings"] = {"path": path, "host": cdn_host}
            elif net == "xhttp":
                stream["xhttpSettings"] = {"path": path, "host": cdn_host, "mode": "auto"}
            if fragment:
                stream["sockopt"] = {"dialerProxy": "fragment"}

            proxy_out = {
                "tag": "proxy",
                "protocol": "vless",
                "settings": {
                    "vnext": [{"address": address, "port": port, "users": [{"id": uid, "encryption": "none"}]}]
                },
                "streamSettings": stream,
            }
            json_profiles.append(build_xray_json(remark, [proxy_out], res_list, national=national, fragment=fragment))

        # Clean IP variants (Arvan for national, Cloudflare otherwise)
        if clean_count > 0:
            ip_file = "arvan-ips.txt" if national else "clean-ips.txt"
            ips = load_ip_list(ip_file)[:clean_count]
            for idx, ip in enumerate(ips, 1):
                remark = f"{'Arvan' if national else 'CF'} Clean {idx:02d} · {ip}"
                params = {
                    "encryption": "none",
                    "security": "tls",
                    "type": "ws",
                    "sni": cdn_host,
                    "host": cdn_host,
                    "path": path,
                    "fp": "chrome",
                    "alpn": "http/1.1",
                }
                uris.append(build_vless_uri(ip, port, uid, remark, params))

    if mode in ("national", "spoof", "all"):
        for dom in sni_list[:6]:
            remark = f"HTTP Spoof · {dom}"
            params = {
                "encryption": "none",
                "security": "none",
                "type": "tcp",
                "headerType": "http",
                "host": dom,
                "path": "/",
            }
            uris.append(build_vless_uri(address, 8080 if port == 443 else port, uid, remark, params))

    if mode in ("reality", "national", "all") and pbk:
        for idx, dom in enumerate(sni_list[:3]):
            remark = f"REALITY Vision · {dom}"
            params = {
                "encryption": "none",
                "flow": "xtls-rprx-vision",
                "security": "reality",
                "type": "tcp",
                "sni": dom,
                "fp": "chrome",
                "pbk": pbk,
                "sid": sid,
            }
            uris.append(build_vless_uri(address, port, uid, remark, params))
            if idx == 0:
                proxy_out = {
                    "tag": "proxy",
                    "protocol": "vless",
                    "settings": {
                        "vnext": [{
                            "address": address,
                            "port": port,
                            "users": [{"id": uid, "encryption": "none", "flow": "xtls-rprx-vision"}],
                        }]
                    },
                    "streamSettings": {
                        "network": "tcp",
                        "security": "reality",
                        "realitySettings": {
                            "serverName": dom,
                            "fingerprint": "chrome",
                            "publicKey": pbk,
                            "shortId": sid,
                        },
                    },
                }
                json_profiles.append(build_xray_json(remark, [proxy_out], res_list, national=national, fragment=False))

    if mode in ("hy2", "all") and hy2_pass:
        uris.append(build_hy2_uri(address, port, hy2_pass, sni_list[0], f"Hysteria2 · {sni_list[0]}", hy2_obfs))

    result = {
        "mode": mode,
        "uuid": uid,
        "path": path,
        "resolvers": res_list,
        "snis": sni_list,
        "uris": uris,
        "json_profiles": json_profiles,
    }
    if as_json:
        return json_profiles
    return result


def main():
    p = argparse.ArgumentParser(description="void-config-gen — Standalone Proxy Config Generator")
    p.add_argument("--mode", choices=["national", "cdn", "reality", "spoof", "hy2", "all"], default="national")
    p.add_argument("--address", default="", help="Server IP or domain")
    p.add_argument("--cdn-host", default="", help="CDN Host / SNI (ArvanCDN or Cloudflare)")
    p.add_argument("--port", type=int, default=443)
    p.add_argument("--uuid", default="", help="VLESS UUID (auto-generated if empty)")
    p.add_argument("--path", default="", help="WS / HTTPUpgrade / XHTTP path (auto-generated if empty)")
    p.add_argument("--sni", default="", help="Comma-separated SNI / Spoof domains")
    p.add_argument("--resolver", default="", help="Comma-separated DNS resolvers")
    p.add_argument("--pbk", default="", help="REALITY public key")
    p.add_argument("--sid", default="", help="REALITY short ID")
    p.add_argument("--hy2-pass", default="", help="Hysteria2 password")
    p.add_argument("--hy2-obfs", default="", help="Hysteria2 Salamander password")
    p.add_argument("--clean", type=int, default=5, help="Number of clean-IP variants (0-20)")
    p.add_argument("--no-fragment", action="store_true")
    p.add_argument("--json", action="store_true", help="Output Xray-core JSON profiles instead of URIs")
    p.add_argument("-o", "--output", default="", help="Write output to file")
    a = p.parse_args()

    res = generate_configs(
        mode=a.mode,
        address=a.address,
        port=a.port,
        uid=a.uuid,
        cdn_host=a.cdn_host,
        path=a.path,
        snis=[x.strip() for x in a.sni.split(",") if x.strip()],
        resolvers=[x.strip() for x in a.resolver.split(",") if x.strip()],
        pbk=a.pbk,
        sid=a.sid,
        hy2_pass=a.hy2_pass,
        hy2_obfs=a.hy2_obfs,
        clean_count=max(0, min(20, a.clean)),
        fragment=not a.no_fragment,
        as_json=a.json,
    )

    if a.json:
        text = json.dumps(res, indent=2, ensure_ascii=False)
    else:
        text = "\n".join(res["uris"])

    if a.output:
        with open(a.output, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        print(f"Saved to {a.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
