# <p align="center">🤖 AI-Based Face Recognition Attendance System with Admin Dashboard</p>
<p align="center"><b>Next-Generation Biometric Attendance & Security Intelligence</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.2.0--Stable-blue?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-v0.104+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Security-Advanced-success?style=for-the-badge" alt="Security">
</p>

---

## 🏛️ Executive Summary

**AI-Based Face Recognition Attendance System** is a state-of-the-art biometric attendance monitoring system designed for high-security environments and modern corporate infrastructures. By leveraging deep learning facial recognition and real-time liveness detection, the system eliminates common vulnerabilities such as "buddy punching" and fraudulent check-ins via digital replicas.

Engineered with a focus on **Premium User Experience** and **Data Integrity**, the platform provides administrators with actionable intelligence through a high-performance Glassmorphism-style dashboard.

---

## ✨ Strategic Capabilities

### 🏢 Intelligent Proximity Terminal
*   **Deep-Metric Recognition**: Utilizing HOG (Histogram of Oriented Gradients) for millisecond-latency face alignment and identification.
*   **Anti-Spoofing Intelligence**: Advanced texture-based liveness detection that identifies and blocks 2D images, digital screens, and mobile displays.
*   **Adaptive Illumination**: Dynamic image preprocessing to ensure high recognition confidence in varying lighting conditions.
*   **Auto-Collision Prevention**: Intelligent time-windowing to prevent redundant attendance marking within identical sessions.

### 🛡️ Core Security Infrastructure
*   **Session Guard (New)**: Automatic administrative timeout after **30 minutes of inactivity** to prevent unauthorized access on shared terminals.
*   **Vectorized Privacy**: Facial data is stored exclusively as 128-dimensional mathematical encodings; no raw biological images are persisted.
*   **Non-Blocking Notifications**: High-speed, professional HTML email alerts triggered instantly upon successful check-in via background tasks.

### 📊 Administrative Intelligence
*   **Glassmorphism Command Center**: A data-driven, aesthetic interface for real-time workforce monitoring.
*   **Granular Analytics**: Visualize peak arrival trends, departmental performance, and audit trails.
*   **Onboarding Engine**: Simplified staff registration with integrated biometric capture and automatic profile generation.

---

## 🛠️ Technology Stack

| Pillar | Technology | Role |
| :--- | :--- | :--- |
| **Backend Architecture** | FastAPI (Python) | High-concurrency async operations and API management. |
| **Vision Core** | face_recognition / Dlib | Deep learning metric-learning for face identification. |
| **Persistence Layer** | SQLite (aiosqlite) | Vector-ready, non-blocking asynchronous data storage. |
| **Interface Design** | Jinja2 / Vanilla CSS | Precision Glassmorphism and specialized UI micro-animations. |
| **Session Security** | SessionMiddleware / JWT | Encrypted session handling and secure state management. |

---

## 🏗️ System Architecture

```mermaid
graph TD
    subgraph "Capture Layer"
    U((Staff Member)) --> K[Attendance Kiosk]
    end

    subgraph "Inference Layer"
    K --> RE[Face Recognition Engine]
    RE --> LD{Liveness Detection}
    end

    subgraph "Data & Alerts"
    LD -- Verified --> DB[(Secured SQLite)]
    DB --> NE[Email Notification Service]
    end

    subgraph "Control Plane"
    A((Admin)) --> D[Management Dashboard]
    D -- Monitoring --> DB
    D -- Auto-Logout --> A
    end

    style K fill:#2563eb,color:#fff
    style D fill:#1e3a8a,color:#fff
    style DB fill:#0f172a,color:#fff
```

---

## ⚡ Deployment Guide

### 📋 Prerequisites

> [!IMPORTANT]
> **Requirement**: This project specifically requires **Python 3.11**. Ensure your environment matches this version to maintain compatibility with the core vision libraries and async handlers.

*   **C++ Build Tools**: Required for compiling the `Dlib` vision engine.
*   **Gmail App Password**: For enabling automated enterprise email alerts.

### ⚙️ Installation

1.  **Initialize Repository**
    ```bash
    git clone https://github.com/Kunal9608/face-recognition-attendance-system.git
    cd face-recognition-attendance-system
    ```

2.  **Environment Preparation (Python 3.11)**
    ```bash
    python -m venv venv
    venv\Scripts\activate  # Windows
    # source venv/bin/activate  # Linux/Mac
    pip install --upgrade pip
    pip install -r requirements.txt
    ```

3.  **Security Configuration**
    Create a `.env` file in the root directory:
    ```env
    ADMIN_SECRET_KEY=your_secure_admin_key
    KIOSK_SECRET_KEY=your_secure_terminal_key
    
    # Email configuration
    EMAIL_SENDER=your-email@gmail.com
    EMAIL_APP_PASSWORD=your-16-digit-app-password
    EMAIL_FROM_NAME=Face Attendance System Notifications
    ```

---

## 🚀 Execution

The system operates as a distributed service. Launch these modules in separate terminal instances:

### 1. Management Ecosystem (Admin)
```bash
python app.py
```
👉 Access: `http://localhost:3000`

### 2. Biometric Kiosk (Terminal)
```bash
python main.py
```
👉 Access: `http://localhost:3001`

---

<p align="center">
  <b>Architected for excellence by Kunal Dixit & the Engineering Team.</b>
  <br>
  © 2026 AI-Based Face Recognition Attendance System. All Rights Reserved.
</p>