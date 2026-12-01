# Sub-loyiha 1: MLOps Factory — ML Yadro (Dataset Versioning, Training, MLflow & Drift) Spetsifikatsiyasi

**Sana:** 2026-12-01  
**Loyiha:** 11. MLOps Factory — Model hayotiy siklini boshqarish platformasi  
**Muhit:** Windows, Python 3.14+, Docker'siz lokal ishga tushirish

---

## 1. Maqsad va Qamrov (Scope)

Sub-loyiha 1 **MLOps Factory** platformasining qayta ishlab chiqariladigan (reproducible) ML yadrosini quradi:
1. Telco Customer Churn sxemasidagi datasetni yuklash, validatsiya qilish va `SHA-256` manifest bilan versiyalash.
2. Data leakage'siz preprocessing va `train/val/test` ajratish.
3. Baseline (`LogisticRegression`) va asosiy (`HistGradientBoostingClassifier`) modellarni o‘qitish, **MLflow** orqali parametr, metrika, git commit, dataset versiya va artefaktlarni qayd etish.
4. Model regression gate (minimal sifat va baseline'dan ustunlik tekshiruvi).
5. Data drift (PSI, KS-test) va prediction drift monitoringi.

Keyingi sub-loyihalarda (2, 3, 4) bu yadro ustiga FastAPI backend & Model Registry, Next.js/React frontend, Aiogram 3 Telegram bot va CI/CD + Prometheus/Grafana qo‘shiladi.

---

## 2. Arxitektura va Papkalar Tuzilmasi

```text
MLOps Factory/
├── data/
│   ├── raw/                  # Xom CSV fayllar (.gitignore da)
│   ├── processed/            # Tozalangan train/val/test CSV/Parquet (.gitignore da)
│   ├── samples/              # Namuna va test datasetlar
│   └── manifests/            # Dataset versiya manifestlari (<id>_v<ver>.json)
├── ml/
│   ├── __init__.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── schema.py         # Telco Churn ustunlar sxemasi va validatsiya qoidalari
│   │   ├── generator.py      # Deterministik Telco Churn namuna generatori
│   │   ├── versioning.py     # SHA-256 hash, manifest yaratish/o‘qish, data quality hisoboti
│   │   └── splitter.py       # Stratified train/val/test split (seed=42)
│   ├── features/
│   │   ├── __init__.py
│   │   └── preprocessing.py  # ColumnTransformer (SimpleImputer, StandardScaler, OneHotEncoder)
│   ├── training/
│   │   ├── __init__.py
│   │   ├── config.py         # TrainingConfig dataclass (model_type, random_state, params)
│   │   └── trainer.py        # Training + MLflow tracking (git_commit, dataset_version, metrics)
│   ├── evaluation/
│   │   ├── __init__.py
│   │   └── evaluator.py      # Metrikalar (roc_auc, f1, precision, recall) + regression gate
│   └── monitoring/
│       ├── __init__.py
│       └── drift.py          # PSI (numeric/categorical), KS-test, prediction drift, thresholds
├── tests/
│   ├── test_data_versioning.py
│   ├── test_preprocessing.py
│   ├── test_training_reproducibility.py
│   ├── test_evaluation_gate.py
│   └── test_drift_monitoring.py
├── docs/
│   ├── dataset-cards/
│   │   └── telco_churn.md
│   └── superpowers/specs/
│       └── 2026-12-01-subproject1-ml-core-design.md
├── pyproject.toml
└── .gitignore
```

---

## 3. Komponentlar va Interfeyslar

### 3.1. Dataset Sxemasi va Sifat Nazorati (`ml/data/schema.py`, `ml/data/versioning.py`)
- **Asosiy ustunlar:**
  - Sonli (`NUMERIC_COLS`): `tenure` (int, 0–120), `MonthlyCharges` (float, 0–500), `TotalCharges` (float, 0–50000).
  - Kategoriyali (`CATEGORICAL_COLS`): `gender`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `Contract`, `PaperlessBilling`, `PaymentMethod`.
  - Binar/Id: `customerID` (str, noyob), `SeniorCitizen` (0/1).
  - Maqsad (`TARGET_COL`): `Churn` (0 yoki 1; string `"Yes"`/`"No"` kelsa `1`/`0` ga normallashtiriladi).
- **Validatsiya:** Majburiy ustunlar yetishmasa, target qiymatlari yaroqsiz bo‘lsa yoki sonli ustunlar manfiy/diapazondan tashqarida bo‘lsa `DatasetValidationError` ko‘tariladi.
- **Data Quality Report:** `row_count`, `duplicate_rows`, `missing_counts`, `target_positive_rate`, `is_valid`.
- **Manifest (`data/manifests/<dataset_id>_v<version>.json`):**
  - `dataset_id`, `version`, `source`, `license`, `sha256`, `row_count`, `columns`, `created_at_utc`, `quality_report`.

### 3.2. Preprocessing va Split (`ml/data/splitter.py`, `ml/features/preprocessing.py`)
- `split_dataset(df, test_size=0.15, val_size=0.15, random_state=42)` → `(train_df, val_df, test_df)` (`stratify=Churn`).
- `build_preprocessor()` → `ColumnTransformer`:
  - Sonli ustunlar: `SimpleImputer(strategy="median")` + `StandardScaler()`.
  - Kategoriyali ustunlar: `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`.
- Preprocessor har doim `Pipeline` ichida faqat `train_df` da `fit` qilinadi (data leakage oldini olish).

### 3.3. Training, MLflow Tracking va Regression Gate (`ml/training/`, `ml/evaluation/`)
- **Qo‘llab-quvvatlanadigan modellar:**
  - `"baseline"`: `LogisticRegression(max_iter=1000, random_state=seed)`
  - `"gbdt"`: `HistGradientBoostingClassifier(random_state=seed)`
- **MLflow Tracking:**
  - Lokal URI: `sqlite:///mlflow.db` yoki `file:./mlruns` (konfiguratsiya orqali, Windows’da muammosiz).
  - Har bir run’da log qilinadigan teglar va parametrlar: `dataset_id`, `dataset_version`, `dataset_sha256`, `git_commit`, `model_type`, `random_state`.
  - Log qilinadigan metrikalar: `val_roc_auc`, `val_f1`, `val_precision`, `val_recall`, `test_roc_auc`, `test_f1`.
  - Artefakt: o‘qitilgan `sklearn.pipeline.Pipeline` (`mlflow.sklearn.log_model`).
- **Regression Gate (`evaluate_and_gate`):**
  - Minimal mezon: `val_roc_auc >= 0.75` va `val_f1 >= 0.45`.
  - Agar baseline metrikasi berilgan bo‘lsa, asosiy model `val_roc_auc >= baseline_roc_auc` shartini bajarishi shart; aks holda `passed_gate = False`.

### 3.4. Drift Monitoring (`ml/monitoring/drift.py`)
- **PSI (Population Stability Index):**
  - Sonli ustunlar uchun reference (`train`) kvantillari asosida 10 ta bin (nolga bo‘linishdan himoyalash uchun `epsilon=1e-6`).
  - Kategoriyali ustunlar uchun barcha noyob qiymatlar bo‘yicha ulushlar taqqoslanadi.
- **KS-test:** Sonli ustunlar uchun `scipy.stats.ks_2samp` (`statistic`, `p_value`).
- **Prediction Drift:** `reference_probs` va `current_probs` o‘rtasida PSI.
- **Status qoidalari:**
  - `max_psi < 0.10` → `"ok"`
  - `0.10 <= max_psi < 0.25` → `"warning"`
  - `max_psi >= 0.25` → `"critical"`

---

## 4. Qabul Mezonlari (Acceptance Criteria)

1. `pytest` barcha unit, data quality, reproducibility, evaluation gate va drift testlaridan **100% muvaffaqiyatli** o‘tadi.
2. Bir xil `dataset_version` va `random_state` bilan ikki marta training yurgizilganda `val_roc_auc` va `test_roc_auc` qiymatlari aynan teng chiqadi.
3. MLflow lokal tracking store’da kamida 2 ta run (`baseline` va `gbdt`) barcha teg, parametr, metrika va model artefakti bilan saqlanadi.
4. Drift moduli normal ma’lumotda `"ok"`, kuchli siljigan (shifted) ma’lumotda `"critical"` statusini qaytaradi.
5. `docs/dataset-cards/telco_churn.md` dataset card to‘liq to‘ldirilgan.
