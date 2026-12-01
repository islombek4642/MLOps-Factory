import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";

export function DriftPanel({ canCheck }: { canCheck: boolean }) {
  const [shiftedCharges, setShiftedCharges] = useState(250);
  const { data: datasets } = useQuery({
    queryKey: ["datasets"],
    queryFn: api.listDatasets,
  });

  const driftMut = useMutation({
    mutationFn: () => {
      const dsId = datasets?.[0]?.id ?? 1;
      const records = Array.from({ length: 10 }, (_, idx) => ({
        customerID: `DRIFT-${idx}`,
        gender: "Female",
        SeniorCitizen: 0,
        Partner: "No",
        Dependents: "No",
        tenure: 2,
        PhoneService: "Yes",
        MultipleLines: "No",
        InternetService: "Fiber optic",
        Contract: "Month-to-month",
        PaperlessBilling: "Yes",
        PaymentMethod: "Electronic check",
        MonthlyCharges: shiftedCharges,
        TotalCharges: shiftedCharges * 2,
      }));
      return api.checkDrift(dsId, records);
    },
  });

  if (!canCheck) return null;

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Data Drift Monitoringi (PSI va KS-test)</h2>
          <p className="text-xs text-slate-400">
            PSI &lt; 0.10 Normal | 0.10–0.25 Ogohlantirish | &gt;= 0.25 Kritik
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <label className="text-slate-400">Sinov oylik to‘lov:</label>
          <input
            type="number"
            value={shiftedCharges}
            onChange={(e) => setShiftedCharges(Number(e.target.value))}
            className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-white"
          />
          <button
            onClick={() => driftMut.mutate()}
            disabled={driftMut.isPending || !datasets?.length}
            className="rounded bg-purple-600 px-3 py-1.5 font-medium text-white hover:bg-purple-500 disabled:opacity-50"
          >
            {driftMut.isPending ? "Tekshirilmoqda..." : "Drift tekshirish"}
          </button>
        </div>
      </div>

      {driftMut.data && (
        <div className="mt-4 space-y-2 text-xs">
          <div className="flex items-center gap-3">
            <span>
              Umumiy holat:{" "}
              <strong className="uppercase">{driftMut.data.overall_status}</strong>
            </span>
            <span className="text-slate-400">Maksimal PSI: {driftMut.data.max_psi.toFixed(4)}</span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {driftMut.data.features.slice(0, 6).map((f) => (
              <div key={f.feature} className="rounded border border-slate-800 bg-slate-950 p-2">
                <div className="flex justify-between">
                  <span className="font-medium">{f.feature}</span>
                  <span className="uppercase text-slate-400">{f.status}</span>
                </div>
                <div className="mt-1 h-1.5 w-full rounded bg-slate-800">
                  <div
                    className={`h-1.5 rounded ${
                      f.status === "critical"
                        ? "bg-rose-500"
                        : f.status === "warning"
                        ? "bg-amber-500"
                        : "bg-emerald-500"
                    }`}
                    style={{ width: `${Math.min(f.psi * 100, 100)}%` }}
                  />
                </div>
                <div className="mt-1 text-[11px] text-slate-400">PSI: {f.psi.toFixed(4)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
