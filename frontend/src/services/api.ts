import type {
  DatasetProfile,
  DatasetRecord,
  DriftReport,
  JobResponse,
  ModelVersion,
  PredictResponse,
  TokenResponse,
  UserProfile,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";

function getToken(): string | null {
  return localStorage.getItem("mlops_access_token");
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Request failed");
  }
  return res.json() as Promise<T>;
}

export const api = {
  register: (payload: { username: string; email: string; password: string; role: string }) =>
    apiFetch<UserProfile>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { username: string; password: string }) =>
    apiFetch<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => apiFetch<UserProfile>("/auth/me"),
  health: () => apiFetch<{ status: string; production_model_version: number | null }>("/health"),
  listDatasets: () => apiFetch<DatasetRecord[]>("/datasets"),
  createDataset: (payload: { dataset_id: string; version: string; n_samples: number }) =>
    apiFetch<DatasetRecord>("/datasets", { method: "POST", body: JSON.stringify(payload) }),
  getDatasetProfile: (id: number) => apiFetch<DatasetProfile>(`/datasets/${id}/profile`),
  runJob: (payload: { dataset_record_id: number; model_type: "baseline" | "gbdt" }) =>
    apiFetch<JobResponse>("/jobs", { method: "POST", body: JSON.stringify(payload) }),
  listModels: () => apiFetch<ModelVersion[]>("/models"),
  promoteModel: (id: number, target_stage: "staging" | "production") =>
    apiFetch<ModelVersion>(`/models/${id}/promote`, {
      method: "POST",
      body: JSON.stringify({ target_stage }),
    }),
  rollbackModel: (id: number) =>
    apiFetch<ModelVersion>(`/models/${id}/rollback`, { method: "POST" }),
  predict: (id: number, record: Record<string, unknown>) =>
    apiFetch<PredictResponse>(`/models/${id}/predict`, {
      method: "POST",
      body: JSON.stringify(record),
    }),
  checkDrift: (dataset_record_id: number, records: Record<string, unknown>[]) =>
    apiFetch<DriftReport>("/monitoring/drift", {
      method: "POST",
      body: JSON.stringify({ dataset_record_id, records }),
    }),
  createBotLinkCode: () => apiFetch<{ code: string }>("/bot/link-code", { method: "POST" }),
};
