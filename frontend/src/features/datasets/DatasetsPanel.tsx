import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../services/api";
import type { DatasetProfile } from "../../types/api";

export function DatasetsPanel({ canEdit }: { canEdit: boolean }) {
  const qc = useQueryClient();
  const [version, setVersion] = useState("1.0.0");
  const [nSamples, setNSamples] = useState(500);
  const [selectedProfile, setSelectedProfile] = useState<DatasetProfile | null>(null);

  const { data: datasets, isLoading, error } = useQuery({
    queryKey: ["datasets"],
    queryFn: api.listDatasets,
  });

  const createMut = useMutation({
    mutationFn: () =>
      api.createDataset({ dataset_id: "telco_churn", version, n_samples: nSamples }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["datasets"] }),
  });

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h2 className="text-lg font-semibold text-white">Datasetlar va Sifat Nazorati</h2>
        {canEdit && (
          <div className="flex items-center gap-2">
            <input
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              placeholder="1.0.0"
              className="w-24 rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white"
            />
            <input
              type="number"
              value={nSamples}
              onChange={(e) => setNSamples(Number(e.target.value))}
              min={50}
              max={10000}
              className="w-24 rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white"
            />
            <button
              onClick={() => createMut.mutate()}
              disabled={createMut.isPending}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {createMut.isPending ? "Yaratilmoqda..." : "+ Yangi versiya yaratish"}
            </button>
          </div>
        )}
      </div>

      {createMut.error && (
        <p className="mt-2 text-xs text-rose-400">{(createMut.error as Error).message}</p>
      )}
      {isLoading && <p className="mt-4 text-sm text-slate-400">Datasetlar yuklanmoqda...</p>}
      {error && <p className="mt-4 text-sm text-rose-400">{(error as Error).message}</p>}
      {!isLoading && datasets?.length === 0 && (
        <p className="mt-4 text-sm text-slate-400">Hozircha datasetlar ro‘yxatga olinmagan.</p>
      )}

      {datasets && datasets.length > 0 && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2">ID</th>
                <th className="py-2">Dataset</th>
                <th className="py-2">Versiya</th>
                <th className="py-2">Qatorlar</th>
                <th className="py-2">SHA-256</th>
                <th className="py-2">Amal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {datasets.map((d) => (
                <tr key={d.id}>
                  <td className="py-2 font-mono">#{d.id}</td>
                  <td className="py-2">{d.dataset_id}</td>
                  <td className="py-2">v{d.version}</td>
                  <td className="py-2">{d.row_count}</td>
                  <td className="py-2 font-mono text-slate-400">{d.sha256.slice(0, 12)}...</td>
                  <td className="py-2">
                    <button
                      onClick={async () => setSelectedProfile(await api.getDatasetProfile(d.id))}
                      className="text-indigo-400 hover:underline"
                    >
                      Profilni ko‘rish
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selectedProfile && (
        <div className="mt-4 rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs">
          <div className="flex justify-between">
            <span className="font-semibold text-indigo-300">
              {selectedProfile.dataset_id} v{selectedProfile.version} Profili
            </span>
            <button onClick={() => setSelectedProfile(null)} className="text-slate-400">
              Yopish
            </button>
          </div>
          <p className="mt-1 text-slate-300">
            Yaroqli: {selectedProfile.quality_report.is_valid ? "Ha" : "Yo‘q"} | Dublikatlar:{" "}
            {selectedProfile.quality_report.duplicate_rows} | Churn ulushi:{" "}
            {(selectedProfile.quality_report.target_positive_rate * 100).toFixed(1)}%
          </p>
        </div>
      )}
    </section>
  );
}
