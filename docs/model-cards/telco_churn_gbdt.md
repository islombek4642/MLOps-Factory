# Model Card: Telco Customer Churn (`telco-churn`)

## 1. Umumiy ma’lumot
- **Model nomi:** `telco-churn`
- **Vazifa:** Mijozning xizmatdan voz kechishini (`Churn = 1`) binar klassifikatsiya qilish.
- **Modellar:**
  - **Baseline:** `LogisticRegression(max_iter=1000, random_state=42)`
  - **Asosiy model:** `HistGradientBoostingClassifier(random_state=42)`
- **Preprocessing:** `ColumnTransformer` (`SimpleImputer` + `StandardScaler` sonli ustunlar uchun; `SimpleImputer` + `OneHotEncoder(handle_unknown="ignore")` kategoriyali ustunlar uchun), faqat `train` to‘plamida `fit` qilinadi.

## 2. Baholash va Regression Gate
- **Split:** Stratified `train (70%) / val (15%) / test (15%)`, `random_state=42`.
- **Metrikalar:** `ROC-AUC`, `F1`, `Precision`, `Recall`.
- **Minimal qabul chegaralari (`ml/evaluation/evaluator.py`):**
  - `val_roc_auc >= 0.75`
  - `val_f1 >= 0.45`
  - Baseline’dan past bo‘lmasligi (`val_roc_auc >= baseline_roc_auc`, agar baseline berilgan bo‘lsa).

## 3. Monitoring va Cheklovlar
- **Drift monitoring:** `ml/monitoring/drift.py` — `PSI < 0.10` (ok), `0.10 <= PSI < 0.25` (warning), `PSI >= 0.25` (critical) + `KS-test`.
- **Cheklovlar:** Model sintetik yoki Telco-sxemali jadval ma’lumotlariga mo‘ljallangan; yangi kategoriyalar `handle_unknown="ignore"` orqali xavfsiz qayta ishlanadi, ammo katta drift aniqlanganda qayta o‘qitish tavsiya etiladi.
