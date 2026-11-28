"""
HTTP Security Headers & SSL/TLS Checker
=======================================

Entry point program.

Contoh pemakaian:
    python3 main.py example.com
    python3 main.py https://example.com --json hasil.json
    python3 main.py example.com --timeout 15 --no-color

Catatan:
- Gunakan hanya pada website milik sendiri atau yang sudah diizinkan.
- Script ini hanya mengecek halaman utama (root URL), bukan crawl seluruh situs.
"""

import argparse
import sys

import urllib3

from config import DEFAULT_TIMEOUT
from report import print_report, save_json
from scanner import scan

# Scanner tetap perlu bisa membaca header dari situs yang sertifikatnya bermasalah.
# Validitas sertifikat akan dicek terpisah di modul tls_check.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def main():
    parser = argparse.ArgumentParser(
        description="Cek header keamanan HTTP dan konfigurasi SSL/TLS sebuah website."
    )
    parser.add_argument("target", help="Domain atau URL, contoh: example.com")
    parser.add_argument(
        "--json",
        nargs="?",
        const="report.json",
        metavar="FILE",
        help="Simpan laporan ke JSON (default: report.json)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Timeout koneksi dalam detik (default: {DEFAULT_TIMEOUT})",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Matikan warna di terminal",
    )
    args = parser.parse_args()

    if args.timeout <= 0:
        print("Error: timeout harus lebih dari 0.")
        return 2

    try:
        report = scan(args.target, args.timeout)
    except ValueError as error:
        print(f"Error: {error}")
        return 2

    use_color = sys.stdout.isatty() and not args.no_color
    print_report(report, use_color)

    if args.json:
        try:
            save_json(report, args.json)
        except OSError as error:
            print(f"Gagal menyimpan JSON: {error}")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
