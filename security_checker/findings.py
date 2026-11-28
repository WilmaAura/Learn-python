"""Model data untuk satu temuan pemeriksaan."""


def make_finding(category, name, status, severity, detail, fix=""):
    """Buat satu temuan dalam bentuk dictionary."""
    return {
        "category": category,
        "name": name,
        "status": status,       # PASS, FAIL, WARN, atau INFO
        "severity": severity,   # CRITICAL, HIGH, MEDIUM, LOW, atau INFO
        "detail": detail,
        "fix": fix,
    }
