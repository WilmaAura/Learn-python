# HTTP Security Headers & SSL/TLS Checker

Script Python sederhana untuk memeriksa keamanan sebuah website dari dua sisi:

1. **HTTP security headers** — header seperti CSP, HSTS, X-Frame-Options, dan lainnya.
2. **SSL/TLS** — validitas sertifikat, masa berlaku, versi TLS, dan kekuatan cipher.

Hasil pemeriksaan ditampilkan sebagai laporan risiko di terminal. Laporan juga bisa
disimpan ke file JSON supaya mudah diolah lagi.

> Gunakan hanya pada website milik sendiri atau website yang sudah kamu dapat izin
> untuk memindainya.

---

## 1. Fitur

- Cek 6 header keamanan penting + deteksi informasi software yang bocor.
- Cek redirect HTTP ke HTTPS.
- Cek sertifikat SSL/TLS: valid, kedaluwarsa, atau akan kedaluwarsa.
- Cek dukungan TLS 1.0, 1.1, 1.2, dan 1.3.
- Cek cipher yang dipakai dan kekuatannya.
- Skor risiko 0–100 dengan grade A–F.
- Output berwarna di terminal (bisa dimatikan dengan `--no-color`).
- Opsi simpan laporan ke JSON.
- Hanya memakai Python + library `requests` dan `urllib3`, jadi cukup ringan.

### Header yang diperiksa

| Header | Fungsi |
|--------|--------|
| `Strict-Transport-Security` | Memaksa browser memakai HTTPS. |
| `Content-Security-Policy` | Membatasi sumber script, style, dan resource lain. |
| `X-Frame-Options` | Mencegah clickjacking. |
| `X-Content-Type-Options` | Mencegah MIME sniffing. |
| `Referrer-Policy` | Mengatur informasi URL yang dikirim ke situs lain. |
| `Permissions-Policy` | Membatasi fitur browser seperti kamera dan geolokasi. |
| `Server`, `X-Powered-By` | Dideteksi sebagai informasi software yang bocor. |

---

## 2. Struktur folder

```
security_checker/
├── main.py            # entry point + parsing argumen terminal
├── scanner.py         # menggabungkan semua pemeriksaan
├── config.py          # konstanta: timeout, user-agent, bobot skor, warna
├── findings.py        # model satu temuan
├── target.py          # parsing domain/URL
├── http_headers.py    # ambil header + cek header keamanan
├── https_redirect.py  # cek redirect HTTP -> HTTPS
├── tls_check.py       # cek sertifikat, versi TLS, cipher
├── report.py          # skor, tampilan terminal, simpan JSON
├── requirements.txt
├── README.md
└── .gitignore
```

Setiap fitur dipisah ke file sendiri supaya mudah dibaca dan diubah.

---

## 3. Kebutuhan

- Python 3.8 atau lebih baru
- Library `requests` dan `urllib3`

Cek versi Python:

```bash
python3 --version
```

---

## 4. Instalasi

Masuk ke folder project:

```bash
cd security_checker
```

Buat virtual environment (opsional, tapi disarankan):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependency:

```bash
pip install -r requirements.txt
```

Kalau tidak ingin memakai `requirements.txt`:

```bash
pip install requests urllib3
```

---

## 5. Cara menjalankan

Cek satu website:

```bash
python3 main.py example.com
```

Kalau tidak menulis `https://`, script otomatis memakai HTTPS.

Cek website tertentu dengan URL lengkap:

```bash
python3 main.py https://github.com
```

Simpan laporan ke JSON:

```bash
python3 main.py example.com --json
```

Perintah di atas membuat file `report.json` di folder saat ini.

Simpan ke nama file tertentu:

```bash
python3 main.py example.com --json hasil_scan.json
```

Ubah timeout koneksi (default 10 detik):

```bash
python3 main.py example.com --timeout 20
```

Matikan warna:

```bash
python3 main.py example.com --no-color
```

Lihat bantuan:

```bash
python3 main.py --help
```

---

## 6. Contoh output

Contoh singkat:

```text
============================================================
  LAPORAN KEAMANAN HTTP & TLS
============================================================
Target      : github.com
Final URL   : https://github.com/
Waktu scan  : 2026-11-28 10:22:42
Skor risiko : 12/100 (B - Baik)
------------------------------------------------------------

[HEADER]
  [PASS] Strict-Transport-Security (HSTS)
         HSTS aktif (max-age=31536000).
  [WARN] Content-Security-Policy (CSP)
         CSP ditemukan, tetapi memakai 'unsafe-inline'.
         Saran: Hindari 'unsafe-inline' dan 'unsafe-eval'; gunakan nonce atau hash.
  [PASS] X-Frame-Options
         Nilai DENY melindungi dari clickjacking.

...

------------------------------------------------------------
RINGKASAN
  PASS : 13
  FAIL : 1
  WARN : 1
  INFO : 1
  Temuan: 1 MEDIUM, 1 LOW
------------------------------------------------------------
```

Kalau host tidak bisa dihubungi sama sekali, skor akan ditampilkan sebagai `N/A`
(Tidak dapat dipindai), bukan angka risiko yang menyesatkan.

Arti status:

| Status | Arti |
|--------|------|
| `PASS` | Sudah baik. |
| `FAIL` | Header tidak ada atau konfigurasi berbahaya. |
| `WARN` | Ada, tetapi nilainya lemah atau kurang ideal. |
| `INFO` | Informasi tambahan, tidak menambah skor risiko. |

---

## 7. Alur kerja program

```
main.py
  |
  v
scanner.scan()
  |
  +--> target.parse_target()          -> ambil scheme, host, port
  |
  +--> http_headers.fetch_headers()   -> ambil response HTTP
  |       |
  |       +--> http_headers.check_security_headers()
  |
  +--> https_redirect.check_https_redirect()
  |
  +--> tls_check.check_tls()
  |
  +--> report.calculate_score()
  |
  v
report.print_report() / report.save_json()
```

---

## 8. Penjelasan kode per file

### 8.1. `config.py`

Berisi konstanta yang dipakai bersama:

```python
DEFAULT_TIMEOUT = 10
USER_AGENT = "SimpleSecurityChecker/1.0"

SEVERITY_POINTS = {
    "CRITICAL": 25,
    "HIGH": 15,
    "MEDIUM": 8,
    "LOW": 4,
    "INFO": 0,
}

COLORS = {
    "PASS": "\033[92m",
    "FAIL": "\033[91m",
    "WARN": "\033[93m",
    "INFO": "\033[96m",
    "BOLD": "\033[1m",
    "RESET": "\033[0m",
}
```

- `DEFAULT_TIMEOUT` — batas waktu koneksi default.
- `USER_AGENT` — identitas script saat mengirim request.
- `SEVERITY_POINTS` — bobot poin untuk menghitung skor risiko.
- `COLORS` — kode warna ANSI untuk terminal.

### 8.2. `findings.py`

Membuat satu temuan dengan bentuk dictionary yang seragam:

```python
def make_finding(category, name, status, severity, detail, fix=""):
    return {
        "category": category,
        "name": name,
        "status": status,
        "severity": severity,
        "detail": detail,
        "fix": fix,
    }
```

Semua modul pemeriksaan memakai fungsi ini, sehingga laporan dan JSON tinggal
membaca field yang sama.

Contoh satu temuan:

```python
{
    "category": "Header",
    "name": "Content-Security-Policy (CSP)",
    "status": "FAIL",
    "severity": "HIGH",
    "detail": "Header CSP tidak ditemukan.",
    "fix": "Tambahkan CSP, misalnya: Content-Security-Policy: default-src 'self'"
}
```

### 8.3. `target.py`

Berisi `parse_target()` dan `host_for_url()`.

```python
def parse_target(target):
    target = target.strip()
    if not target:
        raise ValueError("Target tidak boleh kosong.")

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
```

Fungsi ini:

1. Membuang spasi di awal/akhir input.
2. Menambahkan `https://` kalau user hanya menulis domain.
3. Memastikan scheme hanya `http` atau `https`.
4. Menolak URL yang berisi username/password.
5. Menentukan port default: 443 untuk HTTPS, 80 untuk HTTP.

Path seperti `/blog` sengaja dibuang karena scanner ini hanya memeriksa halaman utama.

```python
def host_for_url(host):
    if ":" in host:
        return f"[{host}]"
    return host
```

Alamat IPv6 mengandung titik dua, jadi harus dibungkus kurung siku saat dipakai di URL,
misalnya `http://[::1]`.

### 8.4. `http_headers.py`

Berisi dua fungsi: mengambil response HTTP dan memeriksa header keamanan.

#### `fetch_headers()`

```python
def fetch_headers(url, timeout):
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
```

- `allow_redirects=True` — mengikuti redirect sampai halaman akhir.
- `verify=False` — tetap bisa membaca header walaupun sertifikat bermasalah.
- `stream=True` — hanya mengambil header, body tidak diunduh seluruhnya.
- Kalau gagal, fungsi mengembalikan `None` dan pesan error.

Validitas sertifikat tidak diabaikan. Sertifikat dicek terpisah di `tls_check.py`
memakai `ssl.create_default_context()`.

#### `check_security_headers()`

Fungsi ini memeriksa header satu per satu.

**HSTS**

```python
hsts = headers.get("Strict-Transport-Security")
if not is_https:
    # HSTS hanya berlaku di HTTPS
elif not hsts:
    # FAIL HIGH
else:
    match = re.search(r"max-age\s*=\s*(\d+)", hsts, re.IGNORECASE)
    max_age = int(match.group(1)) if match else 0
    if max_age < 15552000:
        # WARN MEDIUM
    else:
        # PASS
```

HSTS memaksa browser selalu memakai HTTPS. Nilai `max-age` minimal yang disarankan
adalah 6 bulan (`15552000` detik). Kalau kurang, statusnya `WARN`.

**Content-Security-Policy**

```python
if not csp:
    # FAIL HIGH
else:
    if "'unsafe-inline'" in csp_lower:
        weak_parts.append("'unsafe-inline'")
    if "'unsafe-eval'" in csp_lower:
        weak_parts.append("'unsafe-eval'")
```

CSP membatasi sumber script, style, gambar, dan lain-lain. Kalau header tidak ada,
statusnya `FAIL HIGH`. Kalau ada tetapi memakai `unsafe-inline` atau `unsafe-eval`,
statusnya `WARN MEDIUM`.

**X-Frame-Options**

```python
if xfo.upper() in ("DENY", "SAMEORIGIN"):
    # PASS
elif "frame-ancestors" in csp.lower():
    # PASS, dilindungi CSP
elif xfo:
    # WARN, nilai tidak dianjurkan
else:
    # FAIL MEDIUM
```

Header ini mencegah clickjacking. Kalau `X-Frame-Options` tidak ada tetapi CSP punya
direktif `frame-ancestors`, halaman tetap dianggap terlindungi.

**X-Content-Type-Options**

```python
if xcto.lower() == "nosniff":
    # PASS
else:
    # FAIL LOW
```

`nosniff` mencegah browser menebak tipe file sendiri, sehingga mengurangi risiko
serangan berbasis MIME sniffing.

**Referrer-Policy**

```python
referrer_value = referrer.split(",")[-1].strip().lower()
```

Header ini mengatur seberapa banyak informasi URL yang dikirim ke situs lain. Kalau
tidak ada, statusnya `FAIL LOW`. Nilai `unsafe-url` dianggap berbahaya karena mengirim
URL lengkap.

**Permissions-Policy**

```python
if permissions:
    # PASS
else:
    # FAIL LOW
```

Header ini membatasi fitur browser seperti kamera, mikrofon, dan geolokasi.

**Informasi software**

```python
for header_name in ("Server", "X-Powered-By"):
    value = headers.get(header_name)
    if value:
        # INFO
```

Header `Server` dan `X-Powered-By` bisa membocorkan jenis/versi software. Temuan ini
hanya `INFO` dan tidak menambah skor.

### 8.5. `https_redirect.py`

```python
response = requests.get(
    f"http://{host_for_url(host)}",
    timeout=timeout,
    allow_redirects=True,
    verify=False,
    stream=True,
    ...
)
final_url = response.url

if final_url.startswith("https://"):
    # PASS
elif status >= 400:
    # INFO, redirect tidak bisa diverifikasi
else:
    # FAIL HIGH
```

Fungsi ini membuka `http://host` dan mengikuti redirect. Kalau URL akhir sudah HTTPS,
berarti redirect HTTP ke HTTPS berjalan. Kalau masih HTTP, statusnya `FAIL HIGH`.
Kalau server menolak request HTTP dengan status 4xx/5xx, hasilnya `INFO` karena redirect
tidak bisa diverifikasi dengan pasti.

Pemeriksaan dilewati kalau port bukan 443, karena aturan redirect port 80 tidak relevan
untuk port kustom.

### 8.6. `tls_check.py`

Berisi pemeriksaan sertifikat, versi TLS, dan cipher.

#### `tls_connect()`

```python
def tls_connect(host, port, timeout, min_version=None, max_version=None, allow_legacy=False):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        if min_version is not None:
            context.minimum_version = min_version
        if max_version is not None:
            context.maximum_version = max_version

    if allow_legacy:
        try:
            context.set_ciphers("DEFAULT:@SECLEVEL=0")
        except ssl.SSLError:
            pass

    with socket.create_connection((host, port), timeout=timeout) as raw_socket:
        with context.wrap_socket(raw_socket, server_hostname=host) as tls_socket:
            return tls_socket.version(), tls_socket.cipher()
```

Fungsi ini membuka koneksi TLS lalu mengembalikan versi TLS dan cipher.

`min_version` dan `max_version` dipakai untuk menguji versi TLS tertentu.
`allow_legacy=True` menurunkan security level OpenSSL supaya TLS 1.0/1.1 masih bisa
diuji. Tanpa ini, OpenSSL modern sering menolak protokol lama sebelum menghubungi server.

`verify_mode = ssl.CERT_NONE` dipakai di fungsi ini karena tujuannya hanya melihat versi
dan cipher. Verifikasi sertifikat dilakukan terpisah.

#### `check_certificate()`

```python
seconds_left = ssl.cert_time_to_seconds(not_after) - time.time()
days_left = int(seconds_left // 86400)
```

Menghitung sisa hari:

- kurang dari 0 hari → `FAIL CRITICAL` (kedaluwarsa);
- kurang dari 30 hari → `WARN MEDIUM`;
- 30 hari atau lebih → `PASS`.

Issuer diambil dari `organizationName`, kalau tidak ada memakai `commonName`.

#### `check_tls()`

Menjalankan beberapa pemeriksaan:

1. **Koneksi dasar** — memastikan handshake TLS berhasil dan mencatat versi + cipher.
   Koneksi ini memakai `min_version=TLSv1` dan `allow_legacy=True` supaya server lama
   (TLS 1.0) tetap bisa diperiksa.
2. **Validitas sertifikat** — memakai `ssl.create_default_context()` yang memverifikasi
   rantai sertifikat dan nama host.
3. **Versi protokol** — menguji TLS 1.0, 1.1, 1.2, dan 1.3 satu per satu.
4. **Kekuatan cipher** — menolak cipher di bawah 128 bit atau yang mengandung kata
   lemah seperti `RC4`, `3DES`, `DES`, `NULL`, `MD5`, dan `EXPORT`.

Aturan versi TLS:

| Versi | Kalau didukung | Kalau tidak didukung |
|-------|----------------|----------------------|
| TLS 1.0 | `FAIL HIGH` | `PASS` |
| TLS 1.1 | `WARN MEDIUM` | `PASS` |
| TLS 1.2 | `PASS` | `FAIL HIGH` |
| TLS 1.3 | `PASS` | `INFO` |

TLS 1.2 dianggap wajib untuk keamanan modern. TLS 1.3 sangat disarankan, tetapi belum
semua server mendukungnya.

### 8.7. `report.py`

Berisi perhitungan skor dan tampilan laporan.

#### `calculate_score()`

```python
def calculate_score(findings):
    total = 0
    for finding in findings:
        if finding["status"] in ("FAIL", "WARN"):
            total += SEVERITY_POINTS.get(finding["severity"], 0)
    return min(total, 100)
```

Hanya temuan `FAIL` dan `WARN` yang dihitung. `PASS` dan `INFO` tidak menambah skor.
Total dibatasi maksimal 100.

| Severity | Poin |
|----------|------|
| CRITICAL | 25 |
| HIGH | 15 |
| MEDIUM | 8 |
| LOW | 4 |
| INFO | 0 |

#### `get_grade()` dan `get_risk_label()`

| Skor | Grade | Label |
|------|-------|-------|
| 0 | A | Aman |
| 1–15 | B | Baik |
| 16–35 | C | Cukup |
| 36–55 | D | Berisiko |
| 56–75 | E | Tinggi |
| 76–100 | F | Kritis |
| N/A | N/A | Tidak dapat dipindai |

#### `print_report()`

```python
label = paint(f"[{status}]", status, use_color)
print(f"  {label} {finding['name']}")
print(f"         {finding['detail']}")
if finding["fix"] and status in ("FAIL", "WARN"):
    print(f"         Saran: {finding['fix']}")
```

Mencetak laporan ke terminal, mengelompokkan temuan berdasarkan kategori
(`HEADER`, `HTTPS`, `TLS`), lalu menampilkan ringkasan di bagian bawah.

#### `save_json()`

```python
with open(path, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=2, ensure_ascii=False)
```

Menyimpan seluruh dictionary laporan ke file JSON dengan format yang mudah dibaca.
`ensure_ascii=False` membuat karakter non-ASCII tetap tampil normal.

### 8.8. `scanner.py`

```python
def scan(target, timeout=DEFAULT_TIMEOUT):
    info = parse_target(target)
    findings = []

    response, error = fetch_headers(info["url"], timeout)
    ...
    findings.extend(check_security_headers(response.headers, is_https))
    ...
    findings.append(check_https_redirect(info["host"], info["port"], timeout))
    ...
    findings.extend(check_tls(tls_host, tls_port, timeout))
    ...
    return { ... }
```

Fungsi ini menggabungkan semua langkah:

1. Parsing target.
2. Mengambil header HTTP.
3. Memeriksa header keamanan.
4. Memeriksa HTTPS dan redirect.
5. Memeriksa TLS.
6. Menghitung skor dan ringkasan.
7. Mengembalikan dictionary laporan.

Kalau HTTP dan TLS sama-sama gagal, `scanner.py` memberi `score = None`,
`grade = "N/A"`, dan `risk = "Tidak dapat dipindai"`.

### 8.9. `main.py`

```python
parser.add_argument("target", help="Domain atau URL, contoh: example.com")
parser.add_argument("--json", nargs="?", const="report.json", ...)
parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, ...)
parser.add_argument("--no-color", action="store_true", ...)
```

`main.py` adalah entry point:

1. Membaca argumen terminal.
2. Memvalidasi timeout.
3. Memanggil `scanner.scan()`.
4. Menampilkan laporan dengan `report.print_report()`.
5. Menyimpan JSON kalau `--json` dipakai.

`nargs="?"` dan `const="report.json"` membuat `--json` bisa dipakai dengan atau tanpa
nama file:

- `--json` → `report.json`
- `--json hasil.json` → `hasil.json`

---

## 9. Format laporan JSON

Contoh struktur:

```json
{
  "target": "example.com",
  "url": "https://example.com",
  "final_url": "https://example.com/",
  "scanned_at": "2026-11-28 10:22:42",
  "score": 88,
  "grade": "F",
  "risk": "Kritis",
  "summary": {
    "PASS": 6,
    "FAIL": 8,
    "WARN": 1,
    "INFO": 1
  },
  "severity_summary": {
    "HIGH": 4,
    "MEDIUM": 2,
    "LOW": 3
  },
  "findings": [
    {
      "category": "Header",
      "name": "Strict-Transport-Security (HSTS)",
      "status": "FAIL",
      "severity": "HIGH",
      "detail": "Header HSTS tidak ditemukan.",
      "fix": "Tambahkan: Strict-Transport-Security: max-age=31536000; includeSubDomains"
    }
  ]
}
```

Field penting:

| Field | Arti |
|-------|------|
| `target` | Input asli dari user. |
| `url` | URL yang sudah dinormalisasi. |
| `final_url` | URL akhir setelah redirect. |
| `scanned_at` | Waktu scan. |
| `score` | Skor risiko 0–100, atau `null` kalau host tidak bisa dihubungi. |
| `grade` | Grade A–F, atau `N/A` kalau host tidak bisa dihubungi. |
| `risk` | Label risiko. |
| `summary` | Jumlah temuan per status. |
| `severity_summary` | Jumlah temuan per severity. |
| `findings` | Detail semua temuan. |

---

## 10. Batasan

Script ini sengaja dibuat sederhana. Beberapa hal yang belum dilakukan:

- Hanya memeriksa halaman utama (root URL), tidak crawl seluruh halaman.
- Tidak login, jadi halaman yang butuh autentikasi tidak bisa diperiksa.
- Tidak menguji semua cipher satu per satu; hanya cipher yang dinegosiasikan.
- Hasil TLS 1.0/1.1 bisa berbeda tergantung versi OpenSSL dan kebijakan sistem.
- Pada server yang hanya mendukung TLS 1.0, verifikasi sertifikat bisa ikut gagal karena
  OpenSSL modern menolak protokol tersebut.
- Tidak memeriksa vulnerability seperti SQL injection, XSS, atau open redirect.
- Tidak memeriksa DNS, email security (SPF/DKIM/DMARC), atau port lain.
- Skor risiko adalah perkiraan sederhana, bukan hasil audit profesional.

---

## 11. Troubleshooting

### `ModuleNotFoundError: No module named 'requests'`

Install dependency:

```bash
pip install requests urllib3
```

Kalau memakai virtual environment, pastikan environment-nya sudah aktif.

### `ModuleNotFoundError: No module named 'config'`

Jalankan `main.py` dari dalam folder `security_checker`:

```bash
cd security_checker
python3 main.py example.com
```

Atau jalankan dari root repo dengan path lengkap:

```bash
python3 security_checker/main.py example.com
```

### Koneksi timeout

Naikkan timeout:

```bash
python3 main.py example.com --timeout 30
```

### Sertifikat dianggap tidak valid padahal website normal

Beberapa jaringan memakai proxy yang mengganti sertifikat. Coba jalankan dari jaringan
lain. Untuk website dengan sertifikat self-signed, status `FAIL CRITICAL` memang wajar.

### TLS 1.0/1.1 selalu dianggap tidak didukung

OpenSSL modern bisa memblokir protokol lama. Script sudah mencoba menurunkan security
level, tetapi hasilnya tetap bergantung pada build OpenSSL di sistem.

### Warna tidak muncul

Warna hanya aktif kalau output langsung ke terminal. Kalau output di-pipe ke file, warna
otomatis dimatikan. Bisa juga dimatikan manual dengan `--no-color`.

---

## 12. Etika penggunaan

Scanner ini mengirim request ke server orang lain. Gunakan hanya untuk:

- website milik sendiri;
- website yang sudah memberikan izin tertulis;
- lingkungan laboratorium atau target latihan yang legal.

Jangan memakai script ini untuk memindai situs tanpa izin.
