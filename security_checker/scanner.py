"""Orkestrasi seluruh pemeriksaan menjadi satu laporan."""

import urllib.parse
from datetime import datetime

from config import DEFAULT_TIMEOUT
from findings import make_finding
from http_headers import check_security_headers, fetch_headers
from https_redirect import check_https_redirect
from report import calculate_score, get_grade, get_risk_label
from target import parse_target
from tls_check import check_tls


def scan(target, timeout=DEFAULT_TIMEOUT):
    """Jalankan semua pemeriksaan dan kembalikan satu laporan."""
    info = parse_target(target)
    findings = []

    response, error = fetch_headers(info["url"], timeout)
    final_url = info["url"]

    if error:
        findings.append(make_finding(
            "HTTP", "Pengambilan Header", "FAIL", "HIGH",
            f"Gagal mengambil header dari {info['url']}: {error}",
            "Pastikan domain aktif dan bisa diakses."
        ))
        findings.append(make_finding(
            "HTTPS", "Penggunaan HTTPS", "INFO", "INFO",
            "Penggunaan HTTPS tidak bisa diverifikasi karena koneksi gagal.", ""
        ))
    else:
        final_url = response.url
        is_https = final_url.startswith("https://")
        findings.extend(check_security_headers(response.headers, is_https))
        response.close()

        # Cek penggunaan HTTPS dan redirect dari HTTP.
        if is_https:
            findings.append(make_finding(
                "HTTPS", "Penggunaan HTTPS", "PASS", "-",
                "Situs memakai HTTPS.", ""
            ))
            findings.append(check_https_redirect(info["host"], info["port"], timeout))
        else:
            findings.append(make_finding(
                "HTTPS", "Penggunaan HTTPS", "FAIL", "CRITICAL",
                "Situs tidak memakai HTTPS.",
                "Pasang sertifikat TLS dan redirect semua traffic HTTP ke HTTPS."
            ))

    # Cek TLS hanya jika URL akhir memakai HTTPS.
    final_parts = urllib.parse.urlsplit(final_url)
    tls_host = final_parts.hostname or info["host"]
    tls_port = final_parts.port or (443 if final_parts.scheme == "https" else 80)

    if final_parts.scheme == "https":
        findings.extend(check_tls(tls_host, tls_port, timeout))
    else:
        findings.append(make_finding(
            "TLS", "Pemeriksaan TLS", "INFO", "INFO",
            "Pemeriksaan TLS dilewati karena situs tidak memakai HTTPS.", ""
        ))

    # Kalau HTTP dan TLS sama-sama gagal, beri nilai N/A, bukan skor risiko palsu.
    tls_connected = any(
        finding["name"] == "Koneksi TLS" and finding["status"] == "PASS"
        for finding in findings
    )
    if error and not tls_connected:
        score = None
        grade = "N/A"
        risk = "Tidak dapat dipindai"
    else:
        score = calculate_score(findings)
        grade = get_grade(score)
        risk = get_risk_label(score)

    summary = {"PASS": 0, "FAIL": 0, "WARN": 0, "INFO": 0}
    severity_summary = {}

    for finding in findings:
        summary[finding["status"]] = summary.get(finding["status"], 0) + 1
        if finding["status"] in ("FAIL", "WARN"):
            severity = finding["severity"]
            severity_summary[severity] = severity_summary.get(severity, 0) + 1

    return {
        "target": target,
        "url": info["url"],
        "final_url": final_url,
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "score": score,
        "grade": grade,
        "risk": risk,
        "summary": summary,
        "severity_summary": severity_summary,
        "findings": findings,
    }
