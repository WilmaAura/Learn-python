"""Pengambilan header HTTP dan pemeriksaan header keamanan."""

import re

import requests

from config import USER_AGENT
from findings import make_finding


def fetch_headers(url, timeout):
    """Ambil response HTTP tanpa mengunduh seluruh body."""
    try:
        response = requests.get(
            url,
            timeout=timeout,
            allow_redirects=True,
            verify=False,
            stream=True,
            headers={"User-Agent": USER_AGENT},
        )
        return response, None
    except (requests.RequestException, ValueError) as error:
        return None, str(error)


def check_security_headers(headers, is_https):
    """Periksa header keamanan yang penting."""
    findings = []
    csp = headers.get("Content-Security-Policy", "")

    # --- HSTS ---
    hsts = headers.get("Strict-Transport-Security")
    if not is_https:
        findings.append(make_finding(
            "Header", "Strict-Transport-Security (HSTS)", "INFO", "INFO",
            "HSTS hanya berlaku di HTTPS, sedangkan situs ini tidak memakai HTTPS.",
            "Pasang HTTPS dan redirect semua traffic HTTP ke HTTPS."
        ))
    elif not hsts:
        findings.append(make_finding(
            "Header", "Strict-Transport-Security (HSTS)", "FAIL", "HIGH",
            "Header HSTS tidak ditemukan.",
            "Tambahkan: Strict-Transport-Security: max-age=31536000; includeSubDomains"
        ))
    else:
        match = re.search(r"max-age\s*=\s*(\d+)", hsts, re.IGNORECASE)
        max_age = int(match.group(1)) if match else 0
        if max_age < 15552000:
            findings.append(make_finding(
                "Header", "Strict-Transport-Security (HSTS)", "WARN", "MEDIUM",
                f"max-age={max_age} terlalu pendek (minimal 15552000 detik / 6 bulan).",
                "Naikkan max-age menjadi minimal 15552000 dan tambahkan includeSubDomains."
            ))
        else:
            findings.append(make_finding(
                "Header", "Strict-Transport-Security (HSTS)", "PASS", "-",
                f"HSTS aktif (max-age={max_age}).", ""
            ))

    # --- Content-Security-Policy ---
    if not csp:
        findings.append(make_finding(
            "Header", "Content-Security-Policy (CSP)", "FAIL", "HIGH",
            "Header CSP tidak ditemukan.",
            "Tambahkan CSP, misalnya: Content-Security-Policy: default-src 'self'"
        ))
    else:
        weak_parts = []
        csp_lower = csp.lower()
        if "'unsafe-inline'" in csp_lower:
            weak_parts.append("'unsafe-inline'")
        if "'unsafe-eval'" in csp_lower:
            weak_parts.append("'unsafe-eval'")

        if weak_parts:
            findings.append(make_finding(
                "Header", "Content-Security-Policy (CSP)", "WARN", "MEDIUM",
                "CSP ditemukan, tetapi memakai " + ", ".join(weak_parts) + ".",
                "Hindari 'unsafe-inline' dan 'unsafe-eval'; gunakan nonce atau hash."
            ))
        else:
            findings.append(make_finding(
                "Header", "Content-Security-Policy (CSP)", "PASS", "-",
                "CSP ditemukan.", ""
            ))

    # --- X-Frame-Options ---
    xfo = headers.get("X-Frame-Options", "")
    if xfo.upper() in ("DENY", "SAMEORIGIN"):
        findings.append(make_finding(
            "Header", "X-Frame-Options", "PASS", "-",
            f"Nilai {xfo.upper()} melindungi dari clickjacking.", ""
        ))
    elif "frame-ancestors" in csp.lower():
        findings.append(make_finding(
            "Header", "X-Frame-Options", "PASS", "-",
            "Dilindungi oleh direktif CSP frame-ancestors.", ""
        ))
    elif xfo:
        findings.append(make_finding(
            "Header", "X-Frame-Options", "WARN", "MEDIUM",
            f"Nilai X-Frame-Options '{xfo}' tidak dianjurkan.",
            "Gunakan DENY atau SAMEORIGIN."
        ))
    else:
        findings.append(make_finding(
            "Header", "X-Frame-Options", "FAIL", "MEDIUM",
            "Header X-Frame-Options tidak ditemukan.",
            "Tambahkan: X-Frame-Options: DENY (atau SAMEORIGIN)."
        ))

    # --- X-Content-Type-Options ---
    xcto = headers.get("X-Content-Type-Options", "")
    if xcto.lower() == "nosniff":
        findings.append(make_finding(
            "Header", "X-Content-Type-Options", "PASS", "-",
            "Nilai nosniff sudah aktif.", ""
        ))
    else:
        findings.append(make_finding(
            "Header", "X-Content-Type-Options", "FAIL", "LOW",
            "Header X-Content-Type-Options tidak ditemukan atau bukan nosniff.",
            "Tambahkan: X-Content-Type-Options: nosniff"
        ))

    # --- Referrer-Policy ---
    referrer = headers.get("Referrer-Policy", "")
    # Header bisa berisi beberapa nilai dipisah koma; nilai terakhir yang dipakai.
    referrer_value = referrer.split(",")[-1].strip().lower()
    safe_referrer = {
        "no-referrer",
        "strict-origin",
        "strict-origin-when-cross-origin",
        "same-origin",
        "origin",
        "origin-when-cross-origin",
    }
    if not referrer:
        findings.append(make_finding(
            "Header", "Referrer-Policy", "FAIL", "LOW",
            "Header Referrer-Policy tidak ditemukan.",
            "Tambahkan: Referrer-Policy: strict-origin-when-cross-origin"
        ))
    elif referrer_value in safe_referrer:
        findings.append(make_finding(
            "Header", "Referrer-Policy", "PASS", "-",
            f"Referrer-Policy: {referrer}.", ""
        ))
    elif referrer_value == "unsafe-url":
        findings.append(make_finding(
            "Header", "Referrer-Policy", "FAIL", "MEDIUM",
            "Nilai unsafe-url mengirim URL lengkap ke situs lain.",
            "Ganti dengan strict-origin-when-cross-origin."
        ))
    else:
        findings.append(make_finding(
            "Header", "Referrer-Policy", "WARN", "LOW",
            f"Nilai Referrer-Policy '{referrer}' kurang ideal.",
            "Gunakan strict-origin-when-cross-origin."
        ))

    # --- Permissions-Policy ---
    permissions = headers.get("Permissions-Policy", "")
    if permissions:
        findings.append(make_finding(
            "Header", "Permissions-Policy", "PASS", "-",
            "Permissions-Policy ditemukan.", ""
        ))
    else:
        findings.append(make_finding(
            "Header", "Permissions-Policy", "FAIL", "LOW",
            "Header Permissions-Policy tidak ditemukan.",
            "Batasi fitur browser, misalnya: Permissions-Policy: geolocation=(), camera=()"
        ))

    # --- Informasi yang bocor ---
    for header_name in ("Server", "X-Powered-By"):
        value = headers.get(header_name)
        if value:
            findings.append(make_finding(
                "Header", f"Informasi {header_name}", "INFO", "INFO",
                f"{header_name}: {value}",
                "Sembunyikan versi software jika tidak diperlukan."
            ))

    return findings
