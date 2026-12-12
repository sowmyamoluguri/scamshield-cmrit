# ScamShield – Campus Job & Internship Scam Detector (CMRIT Prototype)

ScamShield helps college students evaluate job and internship offers before paying fees or sharing identity documents. Results present an advisory **risk level based on automated analysis and approved anonymous student reports**.

---

## Quick Start

### Option 1: Single Command (Windows PowerShell)

```powershell
.\start.ps1
```

Starts both servers and waits until the API is healthy:
- **Backend API**: `http://127.0.0.1:8000` (Swagger docs at `/docs`)
- **Frontend UI**: `http://127.0.0.1:5173`

### Option 2: Two Separate Terminals

**Terminal 1 — Backend (FastAPI + SQLite + scikit-learn + AI layer):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend (React + Vite + TypeScript + Tailwind):**
```powershell
cd frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

*(First-time setup if `.venv` or `node_modules` is missing: create venv & `pip install -r backend/requirements.txt`, run `python train_model.py`, and run `npm install` in `frontend/`.)*

---

## Environment Variables

Configure in `.env` (see `.env.example`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `ALLOWED_EMAIL_DOMAIN` | `cmrit.ac.in` | College email domain enforced on signup & login |
| `LLM_PROVIDER` | `mock` | AI provider: `mock`, `gemini`, or `claude` |
| `LLM_API_KEY` | *(empty)* | API key for Gemini or Claude (never hardcoded; falls back to `mock` when empty) |
| `LLM_TIMEOUT_SECONDS` | `8.0` | Timeout before silent fallback to Rules + ML score |
| `DATABASE_URL` | `sqlite:///./scamshield.db` | SQLite locally or PostgreSQL in Docker |

---

## Demo Logins

| Role | Email | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Student** | `student@cmrit.ac.in` | `Demo@2026` | Check offers, upload offer PDF/images, view campus alerts, submit anonymous company reviews (`pending` until approved) |
| **Placement Officer** | `officer@cmrit.ac.in` | `Demo@2026` | Verify CMRIT student signups & roster, moderate student reviews with AI hints & reason, manage **Verified by CMRIT** recruiters, post **Campus Scam Alerts** |

### Verified CMRIT Student Signup Gating
- Signups require both an `@cmrit.ac.in` email and a valid CMRIT USN (e.g. `1CR22CS001`).
- If the `(email, USN)` matches the Placement Cell **Verified Student Roster** (e.g. `rahul.1cr22cs001@cmrit.ac.in` / `1CR22CS001`, `test.demo@cmrit.ac.in` / `1CR23CS042`), the account activates immediately.
- Any unrostered `@cmrit.ac.in` signup is held in `pending` status and blocked from logging in until a **Placement Officer** verifies and approves it under **Officer Dashboard → Student Verification**.

---

## Campus Configuration

- **College Name, Logo & Theme Colors**: Configured in one file at `frontend/src/college.config.json` (logo at `frontend/public/cmrit-logo.svg`).
- **Red-Flag Rules**: Configurable in `backend/config/red_flags.yaml`.

---

## Running Tests & Docker

```powershell
# Backend tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend TypeScript check & production build
cd frontend
npm.cmd run build

# Docker Compose (PostgreSQL + Backend + Frontend)
docker compose up --build
```
