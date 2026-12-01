# Dataset Card: Telco Customer Churn (MLOps Factory)

## 1. Umumiy ma’lumot
- **Dataset ID:** `telco_churn`
- **Manba:** IBM / Kaggle Telco Customer Churn sxemasi asosida deterministik sintetik generator (`ml/data/generator.py`) va CSV yuklash
- **Litsenziya:** `CC0-1.0`
- **Vazifa turi:** Binar klassifikatsiya (`Churn`: `0` = qolgan, `1` = ketgan)

## 2. Schema
- **ID ustuni:** `customerID` (`str`, noyob)
- **Sonli ustunlar (`NUMERIC_COLS`):**
  - `tenure`: `int` (`0..120` oy)
  - `MonthlyCharges`: `float` (`0..500`)
  - `TotalCharges`: `float` (`0..50000`)
- **Kategoriyali ustunlar (`CATEGORICAL_COLS`):**
  - `gender`, `SeniorCitizen`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `Contract`, `PaperlessBilling`, `PaymentMethod`
- **Maqsad (`TARGET_COL`):** `Churn` (`0` yoki `1`; `"Yes"`/`"No"` avtomatik normallashtiriladi)

## 3. Preprocessing va Cheklovlar
- `train (70%) / val (15%) / test (15%)` ga `stratify=Churn` va `random_state=42` bilan bo‘linadi.
- `ColumnTransformer` faqat `train` to‘plamida fit qilinadi (data leakage yo‘q).
- Shaxsiy ma’lumotlar (PII) mavjud emas; `customerID` faqat texnik identifikator sifatida ishlatiladi va model xususiyatlariga kiritilmaydi.
