"""Konstanta yang dipakai oleh seluruh modul."""

DEFAULT_TIMEOUT = 10
USER_AGENT = "SimpleSecurityChecker/1.0"

# Bobot poin untuk setiap tingkat risiko.
SEVERITY_POINTS = {
    "CRITICAL": 25,
    "HIGH": 15,
    "MEDIUM": 8,
    "LOW": 4,
    "INFO": 0,
}

# Kode warna ANSI untuk terminal.
COLORS = {
    "PASS": "\033[92m",   # hijau
    "FAIL": "\033[91m",   # merah
    "WARN": "\033[93m",   # kuning
    "INFO": "\033[96m",   # cyan
    "BOLD": "\033[1m",
    "RESET": "\033[0m",
}
