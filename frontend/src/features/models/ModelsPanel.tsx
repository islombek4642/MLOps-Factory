import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../services/api";
import type { PredictResponse, Role } from "../../types/api";

export function ModelsPanel({ role }: { role: Role }) {
  const qc = useQueryClient();
  const [prediction, setPrediction] = useState<PredictResponse | null>(null);
  const [monthlyCharges, setMonthlyCharges] = useState(89.5);
  const [tenure, setTenure] = useState(4);

  const { data: models, isLoading } = useQuery({
    queryKey: ["models"],
    queryFn: api.listModels,
  });

  const promoteMut = useMutation({
    mutationFn: ({ id, stage }: { id: number; stage: "staging" | "production" }) =>
      api.promoteModel(id, stage),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["models"] });
      qc.invalidateQueries({ queryKey: ["health"] });
    },
  });

  const rollbackMut = useMutation({
    mutationFn: (id: number) => api.rollbackModel(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["models"] });
      qc.invalidateQueries({ queryKey: ["health"] });
    },
  });

  async function handlePredict(modelId: number) {
    const res = await api.predict(modelId, {
      customerID: "WEB-PRED-01",
      gender: "Female",
      SeniorCitizen: 0,
      Partner: "No",
      Dependents: "No",
      tenure,
      PhoneService: "Yes",
      MultipleLines: "No",
      InternetService: "Fiber optic",
      Contract: "Month-to-month",
      PaperlessBilling: "Yes",
      PaymentMethod: "Electronic check",
      MonthlyCharges: monthlyCharges,
      TotalCharges: monthlyCharges * Math.max(tenure, 1),
    });
    setPrediction(res);
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h2 className="text-lg font-semibold text-white">Model Registry va Jonli Bashorat</h2>
        <div className="flex items-center gap-2 text-xs">
          <label className="text-slate-400">Muddat (oy):</label>
          <input
            type="number"
            value={tenure}
            onChange={(e) => setTenure(Number(e.target.value))}
            className="w-16 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-white"
          />
          <label className="text-slate-400">Oylik to‘lov (\$):</label>
          <input
            type="number"
            value={monthlyCharges}
            onChange={(e) => setMonthlyCharges(Number(e.target.value))}
            className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-white"
          />
        </div>
      </div>

      {isLoading && <p className="mt-4 text-sm text-slate-400">Modellar yuklanmoqda...</p>}
      {!isLoading && models?.length === 0 && (
        <p className="mt-4 text-sm text-slate-400">Hozircha o‘qitilgan modellar yo‘q.</p>
      )}

      {models && models.length > 0 && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2">Versiya</th>
                <th className="py-2">Bosqich</th>
                <th className="py-2">Val AUC</th>
                <th className="py-2">Val F1</th>
                <th className="py-2">Gate</th>
                <th className="py-2">Amallar</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {models.map((m) => (
                <tr key={m.id}>
                  <td className="py-2 font-semibold">
                    {m.name} v{m.version_number}
                  </td>
                  <td className="py-2">
                    <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[11px] uppercase">
                      {m.stage}
                    </span>
                  </td>
                  <td className="py-2">{m.metrics.val_metrics?.roc_auc?.toFixed(3) ?? "-"}</td>
                  <td className="py-2">{m.metrics.val_metrics?.f1?.toFixed(3) ?? "-"}</td>
                  <td className="py-2">{m.passed_gate ? "O‘TDI" : "O‘TMADI"}</td>
                  <td className="flex flex-wrap gap-2 py-2">
                    {(role === "admin" || role === "ml_engineer") && m.stage === "candidate" && (
                      <button
                        onClick={() => promoteMut.mutate({ id: m.id, stage: "staging" })}
                        className="rounded bg-amber-600 px-2 py-1 text-white hover:bg-amber-500"
                      >
                        Staging ga o‘tkazish
                      </button>
                    )}
                    {role === "admin" && m.stage === "staging" && (
                      <button
                        onClick={() => promoteMut.mutate({ id: m.id, stage: "production" })}
                        className="rounded bg-emerald-600 px-2 py-1 text-white hover:bg-emerald-500"
                      >
                        Production ga chiqarish
                      </button>
                    )}
                    {role === "admin" && m.stage === "archived" && (
                      <button
                        onClick={() => rollbackMut.mutate(m.id)}
                        className="rounded bg-rose-600 px-2 py-1 text-white hover:bg-rose-500"
                      >
                        Orqaga qaytarish (Rollback)
                      </button>
                    )}
                    <button
                      onClick={() => handlePredict(m.id)}
                      className="rounded bg-indigo-600 px-2 py-1 text-white hover:bg-indigo-500"
                    >
                      Bashorat qilish
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {prediction && (
        <div className="mt-4 rounded-lg border border-indigo-800 bg-indigo-950/40 p-3 text-xs text-indigo-200">
          Natija (v{prediction.model_version}, {prediction.stage}):{" "}
          <strong>{prediction.predicted_churn === 1 ? "KETADI (CHURN)" : "QOLADI"}</strong> (ehtimollik:{" "}
          {(prediction.churn_probability * 100).toFixed(2)}%)
        </div>
      )}
    </section>
  );
}
