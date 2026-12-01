export type Role = "admin" | "ml_engineer" | "viewer";

export interface UserProfile {
  id: number;
  username: string;
  email: string;
  role: Role;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface DatasetRecord {
  id: number;
  dataset_id: string;
  version: string;
  sha256: string;
  row_count: number;
  created_at: string;
}

export interface DatasetProfile extends DatasetRecord {
  columns: string[];
  quality_report: {
    row_count: number;
    duplicate_rows: number;
    missing_counts: Record<string, number>;
    target_positive_rate: number;
    is_valid: boolean;
  };
}

export interface JobResponse {
  id: number;
  dataset_record_id: number;
  model_type: "baseline" | "gbdt";
  random_state: number;
  status: string;
  mlflow_run_id: string | null;
  passed_gate: boolean;
  error_message: string | null;
  created_at: string;
}

export interface ModelVersion {
  id: number;
  name: string;
  version_number: number;
  stage: "candidate" | "staging" | "production" | "archived";
  mlflow_run_id: string;
  dataset_version: string;
  git_commit: string;
  metrics: {
    val_metrics?: Record<string, number>;
    test_metrics?: Record<string, number>;
    gate_reasons?: string[];
  };
  passed_gate: boolean;
  created_at: string;
}

export interface PredictResponse {
  model_id: number;
  model_version: number;
  stage: string;
  predicted_churn: number;
  churn_probability: number;
}

export interface FeatureDrift {
  feature: string;
  kind: string;
  psi: number;
  ks_statistic: number | null;
  ks_p_value: number | null;
  status: "ok" | "warning" | "critical";
}

export interface DriftReport {
  overall_status: "ok" | "warning" | "critical";
  max_psi: number;
  prediction_psi: number | null;
  features: FeatureDrift[];
}
