# Sub-loyiha 3: MLOps Factory — Frontend Dashboard & Aiogram 3 Telegram Bot Spetsifikatsiyasi

**Sana:** 2026-12-01  
**Loyiha:** 11. MLOps Factory — Model hayotiy siklini boshqarish platformasi  
**Muhit:** Windows, Python 3.14+ (Aiogram 3), Node.js 26+ (React + TypeScript + Vite + Tailwind CSS + TanStack Query)

---

## 1. Maqsad va Qamrov

Sub-loyiha 3 **MLOps Factory** platformasining foydalanuvchi interfeyslarini (Web Dashboard va Telegram Bot) yaratadi va Sub-loyiha 2 FastAPI backendiga ulaydi:
1. **Backend Bot Link & Alerts API:** `TelegramLink` jadvali, bir martalik bog‘lash kodi (`/api/v1/bot/link-code`, `/api/v1/bot/verify-link`), so‘nggi alertlar/joblar tarixi (`/api/v1/bot/alerts`, `/api/v1/bot/history`).
2. **Aiogram 3 Telegram Bot (`bot/`):** `/start`, `/link`, `/help`, `/datasets`, `/run`, `/status`, `/alerts`, `/report`, `/history` buyruqlari hamda training tugashi, production deploy/rollback va drift threshold xabarlarini formatlash.
3. **React + TypeScript Frontend (`frontend/`):** Auth (Login/Register), Overview, Datasets Explorer, Training Jobs/Experiments, Model Registry (promote/rollback + Live Predict), Drift Monitoring (PSI/KS vizualizatsiya) va Telegram bog‘lash kodi olish.

---

## 2. Arxitektura va Papkalar Tuzilmasi

```text
bot/
├── __init__.py
├── config.py             # BOT_TOKEN, BACKEND_URL
├── client.py             # Async httpx API client (backend bilan aloqa)
├── handlers/
│   ├── __init__.py
│   └── commands.py       # /start, /link, /help, /datasets, /run, /status, /alerts, /report, /history
├── services/
│   ├── __init__.py
│   └── notifications.py  # Event -> Telegram xabar formatlash (training, deploy, drift)
├── main.py               # Aiogram 3 Dispatcher & polling runner
└── tests/
    └── test_bot_commands.py

frontend/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── index.css         # Tailwind CSS v4
    ├── types/api.ts      # TypeScript DTOlar
    ├── services/api.ts   # Fetch API client (JWT + refresh)
    └── features/
        ├── auth/AuthPanel.tsx
        ├── datasets/DatasetsPanel.tsx
        ├── jobs/JobsPanel.tsx
        ├── models/ModelsPanel.tsx
        └── monitoring/DriftPanel.tsx
```

---

## 3. Qabul Mezonlari

1. `pytest -v` barcha ML (`tests/`), Backend (`backend/tests/`) va Bot (`bot/tests/`) testlaridan **100% o‘tadi**.
2. `frontend/` da `npm run build` (`tsc -b && vite build`) xatosiz yakunlanadi.
3. Web dashboardda real backend bilan login, dataset yaratish, job ishga tushirish, model promote/rollback, inference va drift tekshiruvi ishlaydi.
4. Telegram botda `/link` orqali akkaunt bog‘lanadi va barcha buyruqlar real backend ma’lumotlarini qaytaradi.
