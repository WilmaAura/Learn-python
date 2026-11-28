"""Pemeriksaan sertifikat, versi TLS, dan kekuatan cipher."""

import socket
import ssl
import time
import warnings

from findings import make_finding


def tls_connect(host, port, timeout, min_version=None, max_version=None, allow_legacy=False):
    """Buka koneksi TLS dan kembalikan versi protokol serta cipher."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    # TLS 1.0/1.1 sudah deprecated, jadi warning-nya kita sembunyikan.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        if min_version is not None:
            context.minimum_version = min_version
        if max_version is not None:
            context.maximum_version = max_version

    # Untuk menguji protokol lama, turunkan security level OpenSSL.
    if allow_legacy:
        try:
            context.set_ciphers("DEFAULT:@SECLEVEL=0")
        except ssl.SSLError:
            pass

    with socket.create_connection((host, port), timeout=timeout) as raw_socket:
        with context.wrap_socket(raw_socket, server_hostname=host) as tls_socket:
            return tls_socket.version(), tls_socket.cipher()


def get_cert_name(parts, key):
    """Ambil nilai tertentu dari struktur issuer/subject sertifikat."""
    for part in parts:
        for name, value in part:
            if name == key:
                return value
    return None


def check_certificate(cert):
    """Periksa masa berlaku sertifikat."""
    findings = []
    issuer = get_cert_name(cert.get("issuer", []), "organizationName")
    if not issuer:
        issuer = get_cert_name(cert.get("issuer", []), "commonName") or "Tidak diketahui"

    not_after = cert.get("notAfter", "-")
    try:
        seconds_left = ssl.cert_time_to_seconds(not_after) - time.time()
        days_left = int(seconds_left // 86400)
    except (ValueError, KeyError, TypeError):
        days_left = None

    if days_left is None:
        findings.append(make_finding(
            "TLS", "Masa Berlaku Sertifikat", "INFO", "INFO",
            f"Tanggal kedaluwarsa tidak bisa dibaca: {not_after}", ""
        ))
    elif days_left < 0:
        findings.append(make_finding(
            "TLS", "Masa Berlaku Sertifikat", "FAIL", "CRITICAL",
            f"Sertifikat sudah kedaluwarsa ({not_after}).",
            "Perbarui sertifikat sekarang."
        ))
    elif days_left < 30:
        findings.append(make_finding(
            "TLS", "Masa Berlaku Sertifikat", "WARN", "MEDIUM",
            f"Sertifikat akan kedaluwarsa dalam {days_left} hari ({not_after}).",
            "Perbarui sertifikat sebelum kedaluwarsa."
        ))
    else:
        findings.append(make_finding(
            "TLS", "Masa Berlaku Sertifikat", "PASS", "-",
            f"Sertifikat valid, diterbitkan oleh {issuer}, berlaku sampai {not_after} "
            f"({days_left} hari lagi).", ""
        ))

    return findings


def check_tls(host, port, timeout):
    """Periksa sertifikat, versi TLS, dan kekuatan cipher."""
    findings = []

    # Koneksi dasar tanpa verifikasi, hanya untuk melihat versi dan cipher.
    # min_version=TLSv1 + allow_legacy membuat server lama (TLS 1.0) tetap bisa dicek.
    try:
        version, cipher = tls_connect(
            host, port, timeout,
            min_version=ssl.TLSVersion.TLSv1,
            allow_legacy=True,
        )
    except (ssl.SSLError, OSError) as error:
        findings.append(make_finding(
            "TLS", "Koneksi TLS", "FAIL", "CRITICAL",
            f"TLS handshake gagal: {error}",
            "Pastikan port TLS terbuka dan konfigurasi server benar."
        ))
        return findings

    cipher_name, _, cipher_bits = cipher
    findings.append(make_finding(
        "TLS", "Koneksi TLS", "PASS", "-",
        f"Terhubung memakai {version} dan cipher {cipher_name} ({cipher_bits} bit).", ""
    ))

    # Verifikasi sertifikat memakai CA bawaan sistem.
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as raw_socket:
            with context.wrap_socket(raw_socket, server_hostname=host) as tls_socket:
                cert = tls_socket.getpeercert()
        findings.extend(check_certificate(cert))
    except ssl.SSLCertVerificationError as error:
        reason = error.verify_message or str(error)
        findings.append(make_finding(
            "TLS", "Validitas Sertifikat", "FAIL", "CRITICAL",
            f"Sertifikat tidak valid: {reason}",
            "Gunakan sertifikat dari CA tepercaya dan pastikan nama domain cocok."
        ))
    except (ssl.SSLError, OSError) as error:
        findings.append(make_finding(
            "TLS", "Validitas Sertifikat", "FAIL", "CRITICAL",
            f"Gagal memeriksa sertifikat: {error}",
            "Periksa konfigurasi TLS server."
        ))

    # Uji dukungan versi TLS.
    protocols = [
        ("TLS 1.0", ssl.TLSVersion.TLSv1, "old"),
        ("TLS 1.1", ssl.TLSVersion.TLSv1_1, "old"),
        ("TLS 1.2", ssl.TLSVersion.TLSv1_2, "modern"),
        ("TLS 1.3", ssl.TLSVersion.TLSv1_3, "modern"),
    ]

    for label, version, kind in protocols:
        try:
            tls_connect(host, port, timeout, version, version, allow_legacy=True)
            supported = True
        except (ssl.SSLError, OSError):
            supported = False

        if kind == "old":
            if supported:
                status = "FAIL" if label == "TLS 1.0" else "WARN"
                severity = "HIGH" if label == "TLS 1.0" else "MEDIUM"
                findings.append(make_finding(
                    "TLS", label, status, severity,
                    f"{label} masih didukung oleh server.",
                    f"Nonaktifkan {label}; gunakan TLS 1.2 atau 1.3."
                ))
            else:
                findings.append(make_finding(
                    "TLS", label, "PASS", "-",
                    f"{label} tidak aktif.", ""
                ))
        else:
            if supported:
                findings.append(make_finding(
                    "TLS", label, "PASS", "-",
                    f"{label} didukung.", ""
                ))
            elif label == "TLS 1.2":
                findings.append(make_finding(
                    "TLS", label, "FAIL", "HIGH",
                    "TLS 1.2 tidak didukung.",
                    "Aktifkan TLS 1.2 dan TLS 1.3."
                ))
            else:
                findings.append(make_finding(
                    "TLS", label, "INFO", "INFO",
                    "TLS 1.3 tidak didukung (opsional, tetapi disarankan).",
                    "Aktifkan TLS 1.3 jika memungkinkan."
                ))

    # Periksa kekuatan cipher yang dipakai koneksi utama.
    weak_words = ("RC4", "3DES", "DES", "NULL", "MD5", "EXPORT")
    is_weak = cipher_bits < 128 or any(word in cipher_name.upper() for word in weak_words)

    if is_weak:
        findings.append(make_finding(
            "TLS", "Kekuatan Cipher", "FAIL", "HIGH",
            f"Cipher {cipher_name} ({cipher_bits} bit) tergolong lemah.",
            "Gunakan cipher AES-GCM atau ChaCha20 dengan minimal 128 bit."
        ))
    else:
        findings.append(make_finding(
            "TLS", "Kekuatan Cipher", "PASS", "-",
            f"Cipher {cipher_name} ({cipher_bits} bit) kuat.", ""
        ))

    return findings
