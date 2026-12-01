import { useState } from "react";
import { api } from "../../services/api";

interface AuthPanelProps {
  onAuthenticated: () => void;
}

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"admin" | "ml_engineer" | "viewer">("admin");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "register") {
        await api.register({ username, email, password, role });
      }
      const tokens = await api.login({ username, password });
      localStorage.setItem("mlops_access_token", tokens.access_token);
      localStorage.setItem("mlops_refresh_token", tokens.refresh_token);
      onAuthenticated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Autentifikatsiya xatosi");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto mt-16 max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-xl">
      <h1 className="text-2xl font-bold text-white">MLOps Factory</h1>
      <p className="mt-1 text-sm text-slate-400">
        Model hayotiy sikli, Registry va Drift monitoring platformasi
      </p>

      <div className="mt-6 flex gap-2 rounded-lg bg-slate-950 p-1">
        {(["login", "register"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setMode(tab)}
            className={`flex-1 rounded-md py-1.5 text-sm font-medium transition ${
              mode === tab ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            {tab === "login" ? "Kirish" : "Ro‘yxatdan o‘tish"}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        <div>
          <label className="block text-xs font-medium text-slate-300">Foydalanuvchi nomi</label>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          />
        </div>
        {mode === "register" && (
          <>
            <div>
              <label className="block text-xs font-medium text-slate-300">Elektron pochta</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300">Rol</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as typeof role)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="admin">admin (Administrator)</option>
                <option value="ml_engineer">ml_engineer (ML muhandis)</option>
                <option value="viewer">viewer (Kuzatuvchi)</option>
              </select>
            </div>
          </>
        )}
        <div>
          <label className="block text-xs font-medium text-slate-300">Parol</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          />
        </div>

        {error && (
          <div className="rounded-lg border border-rose-800 bg-rose-950/60 px-3 py-2 text-xs text-rose-200">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-indigo-600 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {loading ? "Yuklanmoqda..." : mode === "login" ? "Kirish" : "Akkaunt yaratish"}
        </button>
      </form>
    </div>
  );
}
