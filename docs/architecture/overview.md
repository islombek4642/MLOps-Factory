# MLOps Factory — Arxitektura va Ma’lumotlar Bazasi Diagrammalari

## 1. Tizim Arxitekturasi

```mermaid
flowchart LR
    Web["Frontend (React + TypeScript + TanStack Query)"] -->|REST + JWT| API["FastAPI Backend (backend/app/main.py)"]
    Bot["Telegram Bot (Aiogram 3, bot/main.py)"] -->|HTTPX /api/v1/bot| API
    API --> DB[("SQLite / SQLAlchemy DB")]
    API --> ML["ML Core (ml/)"]
    ML --> MLflow[("MLflow SQLite Store & Artifacts")]
    ML --> Data[("Versioned Datasets & SHA-256 Manifests")]
```

## 2. Training → Registry → Inference → Drift Oqimi

```mermaid
flowchart TD
    D["Dataset Upload / Generate"] -->|validate_and_normalize| M["SHA-256 Manifest + Quality Report"]
    M --> T["train_and_track (baseline / gbdt)"]
    T -->|MLflow log_model| G{"Regression Gate (AUC >= 0.75, F1 >= 0.45)"}
    G -->|Pass| C["ModelVersion: candidate"]
    C -->|ml_engineer / admin| S["ModelVersion: staging"]
    S -->|admin approve| P["ModelVersion: production"]
    P -->|Inference /predict| I["Real-time Churn Prediction"]
    P -->|Drift /monitoring/drift| DR["PSI & KS-test Alert"]
    P -->|admin rollback| R["Restore Previous ModelVersion"]
```

## 3. ER Diagramma

```mermaid
erDiagram
    User ||--o{ AuditLog : writes
    User ||--o{ DatasetRecord : creates
    User ||--o{ TrainingJob : launches
    User ||--o{ ModelVersion : owns
    User ||--o{ TelegramLink : links
    DatasetRecord ||--o{ TrainingJob : trains_on

    User {
        int id PK
        string username UK
        string email UK
        string role
        bool is_active
    }
    DatasetRecord {
        int id PK
        string dataset_id
        string version
        string sha256
        int row_count
    }
    TrainingJob {
        int id PK
        int dataset_record_id FK
        string model_type
        string status
        string mlflow_run_id
        bool passed_gate
    }
    ModelVersion {
        int id PK
        string name
        int version_number
        string stage
        string mlflow_run_id
        bool passed_gate
    }
    TelegramLink {
        int id PK
        int user_id FK
        string code UK
        string telegram_chat_id
        bool is_used
    }
```
