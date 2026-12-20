#!/usr/bin/env python3
"""Генерирует data/stats.json и data/servers.json из заголовков ответа
оригинального сервера подписки и скачанного Clash-конфига.

Запуск: python3 scripts/update.py [headers_clash.txt]
"""
import base64
import datetime as dt
import json
import math
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]
headers_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "headers_clash.txt"
clash_path = ROOT / "clash.yaml"
data_dir = ROOT / "data"
data_dir.mkdir(exist_ok=True)


def parse_headers(path: pathlib.Path) -> dict:
    headers = {}
    if not path.exists():
        return headers
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line or line.startswith(("HTTP/", "curl", "{", "<")):
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        if key:
            headers[key] = value.strip()  # последнее значение побеждает
    return headers


def split_server_name(name: str) -> tuple:
    """'🇩🇪 Германия [Hysteria2]' -> flag, country, protocol"""
    flag, rest = "", name
    match = re.match(r"^(\S+)\s+(.*)$", name)
    if match and 2 <= len(match.group(1)) <= 8 and all(
        "\U0001F1E6" <= ch <= "\U0001F1FF" for ch in match.group(1)
    ):
        flag, rest = match.group(1), match.group(2)
    protocol = ""
    proto_match = re.search(r"\[([^\]]+)\]", rest)
    if proto_match:
        protocol = proto_match.group(1)
    country = re.sub(r"\s*\[[^\]]+\]", "", rest).strip()
    return flag, country, protocol


def parse_clash_servers(path: pathlib.Path) -> list:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    if "proxies:" not in text:
        return []
    section = text.split("proxies:", 1)[1]
    lines = []
    for line in section.splitlines()[1:]:
        if line and not line[0].isspace() and not line.startswith("- "):
            break  # достигли proxy-groups / rules
        lines.append(line)

    servers, cur = [], None
    for line in lines:
        if line.startswith("- "):  # новый элемент верхнеуровневого списка
            if cur:
                servers.append(cur)
            cur = {}
            rest = line[2:].strip()
        else:
            if cur is None:
                continue
            rest = line.strip()
            if not rest or rest.startswith("- "):
                continue
        if cur is None:
            continue
        key, _, value = rest.partition(":")
        key = key.strip()
        if key in ("name", "type", "server", "port") and value.strip():
            cur[key] = value.strip().strip("'\"")
    if cur:
        servers.append(cur)

    result = []
    for s in servers:
        if not s.get("name"):
            continue
        flag, country, protocol = split_server_name(s["name"])
        result.append(
            {
                "name": s["name"],
                "flag": flag,
                "country": country,
                "protocol": protocol,
                "type": s.get("type", ""),
                "server": s.get("server", ""),
                "port": s.get("port", ""),
            }
        )
    return result


PROTO_STYLE = {
    "hysteria2": "⚡ Hysteria2",
    "vless reality": "🛡️ Reality",
    "vless xhttp": "🚀 XHTTP",
    "vless": "🛡️ VLESS",
    "vmess websocket": "🌐 WebSocket",
    "vmess": "🔸 VMess",
    "trojan": "🔸 Trojan",
    "shadowsocks": "🔸 Shadowsocks",
}


def pretty_name(name: str) -> str:
    """«🇩🇪 Германия [VLESS Reality]» → «🇩🇪 Германия · 🛡️ Reality».

    Флаг остаётся первым emoji — Happ использует его как иконку сервера.
    """
    m = re.match(r"^(.*?)\s*\[(.+?)\]\s*$", name)
    if not m:
        return name
    place, proto = m.group(1).strip(), m.group(2).strip()
    styled = PROTO_STYLE.get(proto.lower(), f"🔸 {proto}")
    result = f"{place} · {styled}"
    return result if len(result) <= 30 else name


def pretty_uri(uri: str) -> str:
    uri = uri.strip()
    if uri.startswith("vmess://"):
        try:
            raw = uri[8:]
            raw += "=" * (-len(raw) % 4)
            cfg = json.loads(base64.b64decode(raw).decode("utf-8"))
            cfg["ps"] = pretty_name(cfg.get("ps", ""))
            enc = base64.b64encode(
                json.dumps(cfg, ensure_ascii=False).encode("utf-8")).decode()
            return "vmess://" + enc
        except Exception:
            return uri
    if "#" not in uri:
        return uri
    head, frag = uri.split("#", 1)
    new = pretty_name(urllib.parse.unquote(frag))
    return f"{head}#{urllib.parse.quote(new, safe='')}"


def main() -> None:
    headers = parse_headers(headers_path)

    info = {}
    for part in headers.get("subscription-userinfo", "").split(";"):
        if "=" in part:
            key, _, value = part.partition("=")
            try:
                info[key.strip()] = int(value.strip())
            except ValueError:
                pass

    now = dt.datetime.now(dt.timezone.utc)
    upload = info.get("upload", 0)
    download = info.get("download", 0)
    total = info.get("total", 0)
    used = upload + download
    expire = info.get("expire")

    days_left = None
    if expire:
        days_left = max(0, math.ceil((expire - now.timestamp()) / 86400))

    try:
        interval = int(headers.get("profile-update-interval", "1"))
    except ValueError:
        interval = 1

    servers = parse_clash_servers(clash_path)

    stats = {
        "fetched_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "upload": upload,
        "download": download,
        "used_bytes": used,
        "total_bytes": total,
        "expire": expire,
        "days_left": days_left,
        "interval_hours": interval,
        "servers_count": len(servers),
    }
    (data_dir / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (data_dir / "servers.json").write_text(
        json.dumps({"updated_at": stats["fetched_at"], "servers": servers},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Подписка для Happ: метаданные в теле файла (#profile-title и т.д.)
    # Источник: https://www.happ.su/main/ru/dev-docs/app-management
    uris_path = ROOT / "configs" / "v2ray.txt"
    if uris_path.exists() and expire and total:
        used_gb_ = used / 1024**3
        total_gb_ = total / 1024**3
        announce = (
            f"🧡 Vlad13890 VPN · осталось {days_left} дн. · "
            f"{used_gb_:.1f} из {total_gb_:.0f} ГБ · "
            "серверы обновляются каждые 30 мин ⚡"
        )[:200]
        announce_b64 = base64.b64encode(announce.encode("utf-8")).decode()
        meta = [
            "#profile-title: 🧡 Vlad13890 VPN",
            f"#profile-update-interval: {interval}",
            f"#subscription-userinfo: upload={upload}; download={download}; "
            f"total={total}; expire={expire}",
            "#profile-web-page-url: https://yarovitsynblitz-art.github.io/Vlad13890-VPN-sub/",
            "#support-url: https://t.me/desertvpn_support_bot",
            f"#announce: base64:{announce_b64}",
        ]
        uris = "\n".join(
            pretty_uri(u) for u in
            uris_path.read_text(encoding="utf-8").splitlines() if u.strip()
        )
        body = "\n".join(meta) + "\n" + uris + "\n"
        for fname in ("subscription.txt", "Vlad13890-VPN.txt"):
            (ROOT / fname).write_text(body, encoding="utf-8")
        print(f"OK: subscription.txt и Vlad13890-VPN.txt обновлены "
              f"(метаданных: {len(meta)})")

    used_gb = used / 1024**3
    total_gb = total / 1024**3
    print(f"OK: серверов={len(servers)}, трафик={used_gb:.2f}/{total_gb:.2f} ГБ, "
          f"осталось дней={days_left}, истекает={expire}")


if __name__ == "__main__":
    main()
