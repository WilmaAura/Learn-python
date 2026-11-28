"""Parsing dan normalisasi target URL."""

import urllib.parse


def parse_target(target):
    """Ubah input domain/URL menjadi bagian-bagian yang dibutuhkan."""
    target = target.strip()
    if not target:
        raise ValueError("Target tidak boleh kosong.")

    # Kalau user hanya menulis "example.com", anggap HTTPS.
    if "://" not in target:
        target = "https://" + target

    parsed = urllib.parse.urlsplit(target)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Target harus berupa domain atau URL http/https.")
    if parsed.username or parsed.password:
        raise ValueError("URL tidak boleh berisi username/password.")

    try:
        port = parsed.port
    except ValueError:
        raise ValueError("Port pada URL tidak valid.")

    if port is None:
        port = 443 if parsed.scheme == "https" else 80

    return {
        "url": f"{parsed.scheme}://{parsed.netloc}",
        "scheme": parsed.scheme,
        "host": parsed.hostname,
        "port": port,
    }


def host_for_url(host):
    """Tambahkan kurung siku untuk alamat IPv6."""
    if ":" in host:
        return f"[{host}]"
    return host
