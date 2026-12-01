# MARKIFY.AI — Biometric Face Recognition Attendance Platform

**Next-Generation Multi-Tenant Biometric Attendance System, Admin Command Portal & External API Provider**

![Version](https://img.shields.io/badge/Version-2.0.0-D4FF24?style=for-the-badge&labelColor=030407)
![Python](https://img.shields.io/badge/Python-3.11.9-1558C9?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Unified-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Security](https://img.shields.io/badge/Encryption-AES--256--GCM-D4FF24?style=for-the-badge&labelColor=030407)

---

## Executive Summary

**MARKIFY.AI** is an end-to-end encrypted, multi-tenant biometric attendance platform built with **FastAPI**, **Dlib**, and **SQLite (`aiosqlite`)**. It serves:

1. **Biometric Kiosk Terminal** (`:3001`) — Responsive centered webcam capture UI with live clock, liveness anti-spoofing, and instant face verification.
2. **Admin Command Portal** (`:3000`) — Staff onboarding, attendance logs, analytics, CSV/PDF reports, global Light/Dark theme sync, and API client management.
3. **Multi-Client Biometric API (`/api/v1/*`)** — Turnkey API-key-authenticated attendance backend for external software (e.g. PathLab, clinics, offices) with strict per-tenant data isolation.

---

## Key Capabilities & Security Architecture

### End-to-End Data & Biometric Encryption
- **AES-256-GCM Field Encryption**: All staff PII (`name`, `dob`, `role`, `salary`, `aadhaar`, `contact`, `email`) and 128-D `face_encoding` vectors are encrypted at rest with unique 96-bit random nonces (`ENCv1:` / `ENCB1:`).
- **HMAC-SHA256 Blind Indexes**: Duplicate checks (`contact`, `aadhaar`, `email`) run against keyed blind indexes without ever exposing plaintext PII in SQL queries.
- **No Raw Photos Persisted**: Only encrypted mathematical face descriptors are stored in SQLite.

### Cybersecurity Hardening
- **Strict Route Protection**: `verify_admin` enforces HTTP `401` on all admin APIs (`/api/staff`, `/api/attendance`, `/api/reports/*`, `/api/settings`, `/api/clients`, `/api/change_password`).
- **Rate Limiting & Payload Guards**: Sliding-window rate limiters on `/api/login` (5 attempts / 5 min) and `/api/mark` & `/api/v1/mark`, plus strict 5 MB base64 image & MIME checks.
- **Hardened Sessions & Headers**: `HttpOnly` + `SameSite=Lax` sessions, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Cache-Control: no-store` on `/api/*`, and CSV formula-injection sanitization.

### Multi-Client API Provider (`/api/v1/*`)
- Provision external clients from **Admin Portal -> API Clients (`/api_keys`)**.
- Generated API keys (`mk_live_...`) are shown **once** on creation/rotation and stored exclusively as keyed **HMAC-SHA256 hashes**.
- Complete `tenant_id` isolation across `staff`, `attendance`, and per-tenant `office_time` / `server_status`.

---

## Project Structure

```text
MARKIFY-FACE-RECOGNITION/
├── main.py                  # Unified launcher (runs :3000 Admin + :3001 Kiosk locally, or $PORT in cloud)
├── requirements.txt         # Binary-wheel-safe dependencies (dlib-bin + opencv-python-headless)
├── Dockerfile               # Production container image (Python 3.11-slim)
├── docker-compose.yml       # Local multi-port Docker Compose setup
├── render.yaml              # Render Blueprint (Docker runtime)
├── runtime.txt              # Python 3.11.9 pin
├── .env.example             # Environment variable template
├── database/init_db.py      # SQLite schema & initial seed
├── face/
│   ├── fr_engine.py         # Pure-dlib + face_recognition_models engine
│   ├── recognition.py       # Adaptive image enhancement & face encoding
│   └── liveness.py          # Anti-spoofing liveness verification
├── models/                  # Async SQLite models (Staff, Attendance, Settings, Admin, ApiKey)
├── routes/                  # Admin, Staff, Attendance, Reports, Settings, API Clients, & v1 API
├── services/                # Business logic, PDF/CSV reports, Email alerts
├── utils/
│   ├── crypto.py            # AES-256-GCM encryption, blind indexes, API key hashing
│   └── security.py          # Rate limiters, payload validation, CSV guard, security headers
├── static/                  # Redesigned #030407 / #D4FF24 / #1558C9 CSS + JS
└── templates/               # Kiosk & Admin Jinja2 templates
```

---

## Quick Start (Local)

### 1. Clone & Configure Environment
```bash
git clone https://github.com/Kunal9608/MARKIFY-FACE-RECOGNITION.git
cd MARKIFY-FACE-RECOGNITION
cp .env.example .env
```
Edit `.env` if needed (if `DATA_ENCRYPTION_KEY` or `ADMIN_SECRET_KEY` are left blank, strong cryptographic keys are auto-generated on first boot).

### 2. Install & Run with Python 3.11
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

- **Admin Dashboard**: `http://localhost:3000`
- **Kiosk Terminal**: `http://localhost:3001`
- **External API v1**: `http://localhost:3001/api/v1/health`

---

## Docker Deployment

### Using Docker Compose (Recommended Locally)
```bash
docker compose up -d --build
```
- **Admin Dashboard**: `http://localhost:3000`
- **Kiosk Terminal**: `http://localhost:3001`
- SQLite data persists in `./database` via volume mount.

### Using Docker CLI (Single Cloud Port Mode)
```bash
docker build -t markify-ai .
docker run -d -p 8000:8000 -e PORT=8000 --env-file .env -v $(pwd)/database:/app/database --name markify markify-ai
```
In single-port cloud mode (`PORT` env var set):
- **Kiosk Terminal**: `http://localhost:8000/`
- **Admin Dashboard**: `http://localhost:8000/login`
- **External API v1**: `http://localhost:8000/api/v1/*`

---

## Deploy on Render

1. Push repository to GitHub.
2. In Render Dashboard, click **New -> Blueprint** (uses [render.yaml](render.yaml) + [Dockerfile](Dockerfile)) **or** **New -> Web Service** with **Docker** runtime.
3. Render automatically binds `$PORT` and generates `DATA_ENCRYPTION_KEY`, `ADMIN_SECRET_KEY`, and `ADMIN_DEFAULT_PASSWORD`.
4. *(Optional)* Attach a Render Persistent Disk mounted at `/app/database` so `database.db` persists across deploys.

---

## External API v1 Quick Reference (For PathLab / External Apps)

Authenticate every request with `X-API-Key: mk_live_YOUR_KEY` from your backend:

| Endpoint | Method | Scope | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/v1/health` | `GET` | — | Verify API key & tenant config |
| `/api/v1/mark` | `POST` | `mark` | Verify face image & mark attendance |
| `/api/v1/attendance` | `GET` | `attendance:read` | Fetch real-time attendance (`?date=YYYY-MM-DD`) |
| `/api/v1/reports/dashboard` | `GET` | `reports:read` | Today's `total_staff`, `present`, `late`, `absent` |
| `/api/v1/reports/analytics` | `GET` | `reports:read` | Monthly/weekly trends & employee stats |
| `/api/v1/reports/csv` & `/pdf` | `GET` | `reports:read` | Download tenant attendance reports |
| `/api/v1/staff` | `GET` / `POST` | `staff:read` / `staff:write` | List or register encrypted tenant staff |
| `/api/v1/staff/{id}` | `PUT` / `DELETE` | `staff:write` | Update or remove tenant staff |

---

© 2026 MARKIFY.AI — Biometric Attendance Platform
