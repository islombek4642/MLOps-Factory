# MLOps Factory — Model Lifecycle Management Platform

Universitet ekspert darajadagi 11-loyiha (**MLOps Factory**): ML modellarini qayta ishlab chiqariladigan (*reproducible*) tarzda o‘qitish, MLflow orqali kuzatish, Model Registry (`candidate → staging → production` + `rollback`), real-time inference, drift monitoring (PSI & KS-test), Web Dashboard va Aiogram 3 Telegram Bot integratsiyasi.

## Texnologik Stek (Docker’siz lokal ishga tushirish)
- **ML Core (`ml/`):** Python 3.14, pandas, numpy, scikit-learn, scipy, MLflow (SQLite backend).
- **Backend (`backend/`):** FastAPI, SQLAlchemy 2, Pydantic v2, PyJWT, bcrypt, SQLite.
- **Frontend (`frontend/`):** React 19, TypeScript, Vite, Tailwind CSS v4, TanStack Query.
- **Telegram Bot (`bot/`):** Aiogram 3, httpx.
- **CI/CD (`.github/workflows/ci.yml`):** GitHub Actions (`pytest -v` + `npm run build`).

## Papkalar Tuzilmasi
- `ml/` — Dataset sxema/generator/versioning, splitter, preprocessing, training, evaluation gate, drift monitoring.
- `backend/` — FastAPI REST API, Auth/RBAC, AuditLog, Jobs, Model Registry, Inference, Drift, Bot Link API.
- `bot/` — Aiogram 3 Telegram bot buyruqlari va bildirishnomalar.
- `frontend/` — Role-based React + TypeScript dashboard.
- `docs/` — Spetsifikatsiyalar, rejalar, Dataset Card, Model Card, Arxitektura & ER diagrammalar.
- `tests/`, `backend/tests/`, `bot/tests/` — Avtomatlashtirilgan testlar.

## O‘rnatish va Ishga Tushirish (Windows)

### Tezkor avtomatik ishga tushirish (tavsiya etiladi)
Istalgan Windows kompyuterda barcha kutubxonalarni o‘rnatish, Backend, Frontend va HTTPS Tunnelni avtomatik yoqish uchun **`start_mlops.bat`** ni ikki marta bosing yoki PowerShell’da ishga tushiring:
```powershell
.\start_mlops.ps1
```
Skript tayyor bo‘lgach, Telegram Serverless botga yuborish uchun `/set_backend https://...` buyrug‘ini chiqarib beradi.

### 1. Muhit o‘zgaruvchilari (qo‘lda sozlash)
`.env.example` faylidan nusxa olib `.env` yarating va `JWT_SECRET_KEY` hamda `TELEGRAM_BOT_TOKEN` qiymatlarini kiriting (hech qachon `.env` ni Git’ga commit qilmang).

### 2. Python bog‘liqliklari va Backend
```powershell
pip install -e ".[dev]"
uvicorn backend.app.main:app --reload --port 8000
```
API hujjatlari (Swagger/OpenAPI): `http://127.0.0.1:8000/docs`

### 3. Frontend Dashboard
```powershell
cd frontend
npm install
npm run dev
```
Dashboard manzili: `http://localhost:3000`

### 4. Telegram Bot (ixtiyoriy, `TELEGRAM_BOT_TOKEN` bilan)
```powershell
$env:TELEGRAM_BOT_TOKEN="your-bot-token"
python -m bot.main
```

## Testlash
```powershell
# Barcha Python testlari (ML + Backend + Bot)
pytest -v

# Frontend TypeScript tekshiruvi va production build
cd frontend
npm run build
```
