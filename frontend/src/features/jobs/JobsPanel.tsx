import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../services/api";

export function JobsPanel({ canRun }: { canRun: boolean }) {
  const qc = useQueryClient();
  const [datasetId, setDatasetId] = useState<number>(1);
  const [modelType, setModelType] = useState<"baseline" | "gbdt">("gbdt");

  const { data: datasets } = useQuery({
    queryKey: ["datasets"],
    queryFn: api.listDatasets,
  });

  const runMut = useMutation({
    mutationFn: () =>
      api.runJob({ dataset_record_id: datasets?.[0]?.id ?? datasetId, model_type: modelType }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["models"] }),
  });

  if (!canRun) return null;

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Model O‘qitish (Training)</h2>
          <p className="text-xs text-slate-400">
            Qayta ishlab chiqariladigan pipeline + MLflow tracking + regression gate
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={datasets?.[0]?.id ?? datasetId}
            onChange={(e) => setDatasetId(Number(e.target.value))}
            className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-white"
          >
            {datasets?.map((d) => (
              <option key={d.id} value={d.id}>
                #{d.id} {d.dataset_id} v{d.version}
              </option>
            ))}
          </select>
          <select
            value={modelType}
            onChange={(e) => setModelType(e.target.value as "baseline" | "gbdt")}
            className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-white"
          >
            <option value="baseline">baseline (LogisticRegression)</option>
            <option value="gbdt">gbdt (HistGBDT)</option>
          </select>
          <button
            onClick={() => runMut.mutate()}
            disabled={runMut.isPending || !datasets?.length}
            className="rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            {runMut.isPending ? "O‘qitilmoqda..." : "O‘qitishni boshlash"}
          </button>
        </div>
      </div>

      {runMut.data && (
        <div className="mt-3 rounded-lg border border-emerald-800/60 bg-emerald-950/30 p-3 text-xs text-emerald-200">
          Vazifa #{runMut.data.id} ({runMut.data.model_type}) — holat: {runMut.data.status}, gate:{" "}
          {runMut.data.passed_gate ? "O‘tdi" : "O‘tmadi"}, MLflow Run: {runMut.data.mlflow_run_id}
        </div>
      )}
      {runMut.error && (
        <p className="mt-2 text-xs text-rose-400">{(runMut.error as Error).message}</p>
      )}
    </section>
  );
}
