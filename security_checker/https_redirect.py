"""Pemeriksaan redirect dari HTTP ke HTTPS."""

import requests

from config import USER_AGENT
from findings import make_finding
from target import host_for_url


def check_https_redirect(host, port, timeout):
    """Cek apakah HTTP di port 80 mengarah ke HTTPS."""
    if port != 443:
        return make_finding(
            "HTTPS", "Redirect HTTP ke HTTPS", "INFO", "INFO",
            f"Pemeriksaan redirect dilewati karena port {port} bukan 443.", ""
        )

    try:
        response = requests.get(
            f"http://{host_for_url(host)}",
            timeout=timeout,
            allow_redirects=True,
            verify=False,
            stream=True,
            headers={"User-Agent": USER_AGENT},
        )
        status = response.status_code
        final_url = response.url
        response.close()

        if final_url.startswith("https://"):
            return make_finding(
                "HTTPS", "Redirect HTTP ke HTTPS", "PASS", "-",
                f"HTTP mengarah ke {final_url}.", ""
            )

        if status >= 400:
            return make_finding(
                "HTTPS", "Redirect HTTP ke HTTPS", "INFO", "INFO",
                f"HTTP menolak request (status {status}); redirect tidak bisa diverifikasi.", ""
            )

        return make_finding(
            "HTTPS", "Redirect HTTP ke HTTPS", "FAIL", "HIGH",
            f"HTTP {status} tidak mengarah ke HTTPS (berakhir di {final_url}).",
            "Tambahkan redirect 301/308 dari HTTP ke HTTPS."
        )
    except (requests.RequestException, ValueError) as error:
        return make_finding(
            "HTTPS", "Redirect HTTP ke HTTPS", "INFO", "INFO",
            f"Port 80 tidak bisa diakses ({error}).", ""
        )
