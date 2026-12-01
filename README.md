<div align="center">

# MARKIFY.AI — Biometric Face Recognition Attendance Platform

**End-to-End Encrypted, Multi-Tenant Biometric Attendance System, Admin Command Portal & External API Provider**

![Version](https://img.shields.io/badge/Version-2.0.0-D4FF24?style=for-the-badge&labelColor=030407)
![Python](https://img.shields.io/badge/Python-3.11.9-1558C9?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Unified%20ASGI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Encryption](https://img.shields.io/badge/Data%20At%20Rest-AES--256--GCM-D4FF24?style=for-the-badge&labelColor=030407)
![Docker](https://img.shields.io/badge/Docker-Ready-1558C9?style=for-the-badge&logo=docker&logoColor=white)

</div>

---

## 1. Project Overview

**MARKIFY.AI** is a full-stack biometric attendance platform engineered around **FastAPI**, **Dlib**, **OpenCV**, and **SQLite (`aiosqlite`)**. From a single unified entrypoint ([main.py](main.py)), it delivers three integrated capabilities:

1. **Biometric Kiosk Terminal (`:3001`)** — Centered, mobile/tablet/desktop responsive webcam terminal with live clock, always-on reticle HUD, anti-spoofing liveness verification, and real-time face matching.
2. **Admin Command Portal (`:3000`)** — Staff registration with live face capture, real-time attendance monitoring, 7-day/weekly/monthly analytics charts, CSV & PDF report exports, global Light/Dark theme synchronization, and multi-client API key management.
3. **Multi-Client External API (`/api/v1/*`)** — Scoped, API-key-authenticated biometric backend allowing external applications (e.g., clinics, diagnostic labs, branch offices) to register staff, mark attendance, and pull real-time dashboards without maintaining their own face recognition engine or attendance database.

---

## 2. System Architecture

```mermaid
flowchart TB
    subgraph Clients["Client Layer"]
        K["Kiosk Terminal (:3001)"]
        A["Admin Portal (:3000)"]
        E["External App Backend (e.g. PathLab)<br/>Header: X-API-Key"]
    end

    subgraph Core["MARKIFY.AI Unified ASGI Core (main.py)"]
        MW["Security Headers + Session Guard + Rate Limiters"]
        LV["2D Anti-Spoofing Liveness (Canny / HSV / Blur)"]
        FE["Face Engine (Adaptive Enhance + Dlib 128-D Vector)"]
        CR["Crypto Layer (AES-256-GCM + HMAC-SHA256 Blind Index)"]
    end

    subgraph Storage["Isolated Multi-Tenant Storage"]
        DB[("SQLite WAL (database.db)<br/>tenant_id partitioned")]
    end

    K --> MW
    A --> MW
    E --> MW
    MW --> LV --> FE --> CR --> DB
```

---

## 3. Core Features

### Biometric & Vision Pipeline
- **Adaptive Illumination & Quality Gate**: Evaluates brightness, blur (Laplacian variance), cool color tint, and contrast before conditionally applying gamma correction, grey-world white balance, CLAHE, and sharpening ([face/recognition.py](face/recognition.py)).
- **2D Liveness Anti-Spoofing**: Rejects flat screens, digital displays, and printed photos using Laplacian blur gating, bounding-box border edge density (Canny), and HSV color gamut variance ([face/liveness.py](face/liveness.py)).
- **Portable Dlib Engine**: Uses `dlib-bin` + `face_recognition_models` via [face/fr_engine.py](face/fr_engine.py) for clean cross-platform deployment without source C++ compilation.

### Security & End-to-End Data Encryption
- **AES-256-GCM At-Rest Encryption**: All sensitive staff fields (`name`, `dob`, `role`, `salary`, `aadhaar`, `contact`, `email`) and 128-dimensional `face_encoding` blobs are encrypted with unique 96-bit random nonces (`ENCv1:` / `ENCB1:`) in [utils/crypto.py](utils/crypto.py).
- **HMAC-SHA256 Blind Indexes**: Uniqueness validation across `contact`, `aadhaar`, and `email` executes via keyed blind indexes (`contact_hash`, `aadhaar_hash`, `email_hash`) without storing plaintext PII.
- **No Raw Biological Photos Stored**: Only encrypted 128-D numerical embeddings are persisted.
- **Authentication & Abuse Controls**:
  - Mandatory `verify_admin` session guard (`HTTP 401` on all admin endpoints).
  - Sliding-window IP rate limiting on `/api/login` (5 failed attempts / 5 min) and `/api/mark` / `/api/v1/mark` ([utils/security.py](utils/security.py)).
  - Base64 image payload validation (MIME whitelist + 5 MB size cap).
  - CSV formula-injection sanitization (`=`, `+`, `-`, `@` prefix neutralization).
  - Security headers (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Cache-Control: no-store` on `/api/*`).

### Multi-Client Tenant Isolation
- Every external client provisioned in **Admin Portal → API Clients (`/api_keys`)** receives an isolated `tenant_id`, configurable `office_time` cutoff, `online`/`offline` toggle, and granular permission scopes (`mark`, `attendance:read`, `staff:read`, `staff:write`, `reports:read`).
- API keys (`mk_live_...`) are displayed **once** upon generation or rotation and stored exclusively as keyed **HMAC-SHA256 hashes**.
- Staff records, face matching pools, attendance logs, and analytics are strictly partitioned by `tenant_id`.

---

## 4. Directory Structure

```text
MARKIFY-FACE-RECOGNITION/
├── main.py                     # Unified launcher (runs :3000 Admin + :3001 Kiosk, or $PORT)
├── requirements.txt            # Binary-wheel dependencies
├── runtime.txt                 # Python 3.11.9 runtime specification
├── Dockerfile                  # Production container build
├── docker-compose.yml          # Multi-port container orchestration with DB volume
├── .dockerignore               # Container build exclusions
├── .env.example                # Environment variable template
├── database/
│   └── init_db.py              # SQLite schema initialization (admin, settings, staff, attendance, api_keys)
├── face/
│   ├── fr_engine.py            # Pure-dlib + face_recognition_models wrapper
│   ├── recognition.py          # Adaptive image preprocessing & 128-D face encoding
│   └── liveness.py             # Anti-spoofing heuristics
├── models/
│   ├── db.py                   # Async SQLite connection manager (WAL mode)
│   ├── admin_model.py          # Admin credentials store
│   ├── staff_model.py          # Encrypted staff CRUD & plaintext auto-migration
│   ├── attendance_model.py     # Tenant-scoped attendance queries & analytics
│   ├── settings_model.py       # Global kiosk/UI settings store
│   └── api_key_model.py        # Multi-tenant client & hashed API key lifecycle
├── routes/
│   ├── admin_routes.py         # /api/login, /api/logout, /api/change_password
│   ├── staff_routes.py         # /api/staff/*
│   ├── attendance_routes.py    # /api/mark, /api/attendance
│   ├── report_routes.py        # /api/reports/* (dashboard, trend, analytics, csv, pdf)
│   ├── settings_routes.py      # /api/settings/*
│   ├── api_keys_routes.py      # /api/clients/* (create, toggle, rotate, delete)
│   └── v1_routes.py            # /api/v1/* (external API-key-authenticated endpoints)
├── services/                   # Business logic, PDF/CSV generation, SMTP alerts
├── utils/
│   ├── crypto.py               # AES-256-GCM, blind index, API key generation/hashing
│   ├── security.py             # RateLimiter, image validator, CSV sanitizer, headers
│   ├── hash.py                 # Werkzeug password hashing
│   ├── response.py             # Standardized JSON response helpers
│   └── time_utils.py           # Late-arrival calculation
├── static/                     # Global design system, Kiosk/Admin CSS, button FX & JS
└── templates/                  # Kiosk terminal & Admin portal HTML templates
```

---

## 5. Configuration (`.env`)

Copy `.env.example` to `.env` in the root directory:

```env
DATA_ENCRYPTION_KEY=        # Auto-generated 256-bit key on first startup if empty
ADMIN_SECRET_KEY=           # Auto-generated session signing secret if empty
ADMIN_DEFAULT_PASSWORD=     # Initial admin password on fresh DB creation
HTTPS_ONLY=false            # Set true behind HTTPS reverse proxy
ADMIN_PORT=3000             # Local Admin Portal port
KIOSK_PORT=3001             # Local Kiosk Terminal port

# Optional SMTP Email Notifications
EMAIL_SENDER=
EMAIL_APP_PASSWORD=
EMAIL_FROM_NAME=Markify Face Attendance
```

> **Note:** On fresh database creation without `ADMIN_DEFAULT_PASSWORD`, [init_db.py](database/init_db.py) generates a random one-time password for user `admin` and prints it to stdout.

---

## 6. Running the Project

### Local Python Setup (Python 3.11)
```bash
git clone https://github.com/Kunal9608/MARKIFY-FACE-RECOGNITION.git
cd MARKIFY-FACE-RECOGNITION

python -m venv venv
# Windows:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Access locally:
- **Admin Dashboard**: `http://localhost:3000`
- **Kiosk Terminal**: `http://localhost:3001`
- **External API v1**: `http://localhost:3001/api/v1/health`

### Docker & Docker Compose
```bash
# Multi-port local deployment (:3000 & :3001) with persistent ./database volume
docker compose up -d --build
```
Or run as a single-port container using `PORT`:
```bash
docker build -t markify-ai .
docker run -d -p 8000:8000 -e PORT=8000 --env-file .env -v $(pwd)/database:/app/database --name markify markify-ai
```
In single-port mode (`PORT` set), `/` serves the Kiosk Terminal, `/login` serves the Admin Portal, and `/api/v1/*` serves external API clients on the same port.

---

## 7. External Multi-Client API (`/api/v1/*`)

Every external request must pass the client's API key from a secure backend via the `X-API-Key` header (or `Authorization: Bearer <key>`).

### Endpoints

| Endpoint | Method | Required Scope | Description |
| :--- | :--- | :--- | :--- |
| `/api/v1/health` | `GET` | *(valid key)* | Returns `client_name`, `tenant_id`, `scopes`, `server_status`, `office_time` |
| `/api/v1/mark` | `POST` | `mark` | Liveness + encrypted face match; marks tenant attendance |
| `/api/v1/attendance` | `GET` | `attendance:read` | Query logs (`?date=YYYY-MM-DD&emp_id=&start=&end=&limit=`) |
| `/api/v1/reports/dashboard` | `GET` | `reports:read` | Returns `{total_staff, present, late, absent}` for today |
| `/api/v1/reports/activity` | `GET` | `reports:read` | Recent check-in activity feed (`?limit=10`) |
| `/api/v1/reports/trend` | `GET` | `reports:read` | 7-day attendance trend |
| `/api/v1/reports/analytics` | `GET` | `reports:read` | Employee %, top late list, weekly & monthly summaries |
| `/api/v1/reports/csv` | `GET` | `reports:read` | Download tenant attendance CSV (`?date=YYYY-MM-DD`) |
| `/api/v1/reports/pdf` | `GET` | `reports:read` | Download daily or individual PDF report |
| `/api/v1/staff` | `GET` | `staff:read` | List all decrypted staff profiles for the tenant |
| `/api/v1/staff/verify_face` | `POST` | `staff:write` | Pre-check liveness & duplicate face before onboarding |
| `/api/v1/staff/verify_details` | `POST` | `staff:write` | Check duplicate `contact`, `aadhaar`, `email` within tenant |
| `/api/v1/staff` | `POST` | `staff:write` | Onboard staff with AES-256-GCM encrypted PII & face vector |
| `/api/v1/staff/{staff_id}` | `PUT` | `staff:write` | Update tenant staff details |
| `/api/v1/staff/{staff_id}` | `DELETE` | `staff:write` | Delete tenant staff & associated attendance history |

### Example: Marking Attendance (`POST /api/v1/mark`)
**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ..."
}
```
**Response (`200 OK`):**
```json
{
  "success": true,
  "message": "Attendance processed.",
  "data": {
    "tenant_id": "pathlab-9f2a1c",
    "employee_code": "PL101",
    "name": "RAHUL SHARMA",
    "date": "2026-12-01",
    "time": "09:04:12",
    "status": "Late",
    "confidence": "94.6%",
    "late_duration": "4 mins"
  }
}
```

### Example: Registering Staff (`POST /api/v1/staff`)
```json
{
  "name": "RAHUL SHARMA",
  "employee_code": "PL101",
  "dob": "1996-05-10",
  "role": "PHLEBOTOMIST",
  "aadhaar": "1234-5678-9012",
  "contact": "+91 9876543210",
  "email": "rahul@pathlab.in",
  "salary": 28000,
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ..."
}
```

---

<div align="center">
  <b>MARKIFY.AI — Biometric Attendance & Multi-Tenant Identity Platform</b><br/>
  © 2026 All Rights Reserved.
</div>
