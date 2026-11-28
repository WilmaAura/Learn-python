"""Perhitungan skor dan tampilan laporan."""

import json

from config import COLORS, SEVERITY_POINTS


def paint(text, color_name, enabled):
    """Beri warna pada teks jika warna diaktifkan."""
    if not enabled:
        return text
    return COLORS.get(color_name, "") + text + COLORS["RESET"]


def calculate_score(findings):
    """Hitung skor risiko dari semua temuan FAIL dan WARN."""
    total = 0
    for finding in findings:
        if finding["status"] in ("FAIL", "WARN"):
            total += SEVERITY_POINTS.get(finding["severity"], 0)
    return min(total, 100)


def get_grade(score):
    """Ubah skor menjadi grade A-F."""
    if score == 0:
        return "A"
    if score <= 15:
        return "B"
    if score <= 35:
        return "C"
    if score <= 55:
        return "D"
    if score <= 75:
        return "E"
    return "F"


def get_risk_label(score):
    """Label risiko yang mudah dibaca."""
    labels = {
        "A": "Aman",
        "B": "Baik",
        "C": "Cukup",
        "D": "Berisiko",
        "E": "Tinggi",
        "F": "Kritis",
    }
    return labels[get_grade(score)]


def print_report(report, use_color):
    """Tampilkan laporan ke terminal."""
    line = "=" * 60
    print(line)
    print("  LAPORAN KEAMANAN HTTP & TLS")
    print(line)
    print(f"Target      : {report['target']}")
    print(f"Final URL   : {report['final_url']}")
    print(f"Waktu scan  : {report['scanned_at']}")

    if report["score"] is None:
        print("Skor risiko : N/A (Tidak dapat dipindai)")
    else:
        if report["score"] <= 15:
            score_color = "PASS"
        elif report["score"] <= 55:
            score_color = "WARN"
        else:
            score_color = "FAIL"

        score_text = paint(f"{report['score']}/100", score_color, use_color)
        print(f"Skor risiko : {score_text} ({report['grade']} - {report['risk']})")
    print("-" * 60)

    last_category = None
    for finding in report["findings"]:
        if finding["category"] != last_category:
            print()
            print(paint(f"[{finding['category'].upper()}]", "BOLD", use_color))
            last_category = finding["category"]

        status = finding["status"]
        label = paint(f"[{status}]", status, use_color)
        print(f"  {label} {finding['name']}")
        print(f"         {finding['detail']}")
        if finding["fix"] and status in ("FAIL", "WARN"):
            print(f"         Saran: {finding['fix']}")

    print()
    print("-" * 60)
    print(paint("RINGKASAN", "BOLD", use_color))
    print(f"  PASS : {report['summary'].get('PASS', 0)}")
    print(f"  FAIL : {report['summary'].get('FAIL', 0)}")
    print(f"  WARN : {report['summary'].get('WARN', 0)}")
    print(f"  INFO : {report['summary'].get('INFO', 0)}")

    severity = report["severity_summary"]
    if severity:
        parts = []
        for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
            if level in severity:
                parts.append(f"{severity[level]} {level}")
        print("  Temuan: " + ", ".join(parts))
    else:
        print("  Temuan: tidak ada masalah yang terdeteksi.")

    print("-" * 60)


def save_json(report, path):
    """Simpan laporan ke file JSON."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)
    print(f"\nLaporan JSON disimpan ke: {path}")
