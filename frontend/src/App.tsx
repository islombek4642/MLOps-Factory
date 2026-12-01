import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./services/api";
import { AuthPanel } from "./features/auth/AuthPanel";
import { DatasetsPanel } from "./features/datasets/DatasetsPanel";
import { JobsPanel } from "./features/jobs/JobsPanel";
import { ModelsPanel } from "./features/models/ModelsPanel";
import { DriftPanel } from "./features/monitoring/DriftPanel";

export function App() {
  const qc = useQueryClient();
  const [hasToken, setHasToken] = useState(() => Boolean(localStorage.getItem("mlops_access_token")));
  const [linkCode, setLinkCode] = useState<string | null>(null);

  const { data: user, isError } = useQuery({
    queryKey: ["me"],
    queryFn: api.me,
    enabled: hasToken,
    retry: false,
  });

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    enabled: hasToken && Boolean(user),
  });

  function handleLogout() {
    localStorage.removeItem("mlops_access_token");
    localStorage.removeItem("mlops_refresh_token");
    setHasToken(false);
    qc.clear();
  }

  if (!hasToken || isError || !user) {
    return (
      <AuthPanel
        onAuthenticated={() => {
          setHasToken(true);
          qc.invalidateQueries({ queryKey: ["me"] });
        }}
      />
    );
  }

  const canEdit = user.role === "admin" || user.role === "ml_engineer";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80 px-6 py-4">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-white">MLOps Factory</h1>
            <p className="text-xs text-slate-400">
              Foydalanuvchi: <strong>{user.username}</strong> ({user.role}) | Production model:{" "}
              {health?.production_model_version ? `v${health.production_model_version}` : "Yo‘q"}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={async () => setLinkCode((await api.createBotLinkCode()).code)}
              className="rounded-lg border border-indigo-700 bg-indigo-950/60 px-3 py-1.5 text-xs font-medium text-indigo-200 hover:bg-indigo-900"
            >
              Telegram bog‘lash kodi
            </button>
            <button
              onClick={handleLogout}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
            >
              Chiqish
            </button>
          </div>
        </div>
        {linkCode && (
          <div className="mx-auto mt-3 max-w-6xl rounded-lg border border-indigo-800 bg-indigo-950/50 px-4 py-2 text-xs text-indigo-200">
            Telegram botga bir martalik kodni yuboring:{" "}
            <code className="font-mono font-bold">/link {linkCode}</code>
          </div>
        )}
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-6">
        <DatasetsPanel canEdit={canEdit} />
        <JobsPanel canRun={canEdit} />
        <ModelsPanel role={user.role} />
        <DriftPanel canCheck={canEdit} />
      </main>
    </div>
  );
}

export default App;
