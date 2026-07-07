import { useState } from "react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { Mail, Lock, Loader2 } from "lucide-react";
import { login, fetchMe } from "../api/endpoints";
import { useAuthStore } from "../store/authStore";

export default function LoginScreen() {
  const navigate = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);
  const setUser = useAuthStore((s) => s.setUser);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access_token, refresh_token } = await login(email, password);
      setTokens(access_token, refresh_token);
      const me = await fetchMe();
      setUser(me);
      setTimeout(() => navigate("/meetings"), 500);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ?? "Login failed. Check your credentials."
      );
      setLoading(false);
    }
  }

  return (
    <div className="aurora flex h-screen w-screen items-center justify-center">
      <motion.div
        initial={{ opacity: 0, y: 20, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        className="glass w-[420px] rounded-3xl p-10 shadow-card"
      >
        <div className="mb-6 flex flex-col items-center gap-3">
          <img src="/icons/login-hero.png" alt="" className="h-24 w-24 rounded-2xl object-cover" />
          <div className="text-center">
            <h1 className="text-2xl font-bold text-white">Meeting Intelligence</h1>
            <p className="text-sm text-slate-400">Sign in to continue</p>
          </div>
        </div>

        <form onSubmit={handleLogin} className="space-y-4">
          <div className="relative">
            <Mail
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"
            />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full rounded-xl border border-white/10 bg-bg-card/70 py-3 pl-11 pr-4 text-sm text-slate-100 outline-none transition focus:border-brand/60 focus:ring-2 focus:ring-brand/30"
            />
          </div>

          <div className="relative">
            <Lock
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"
            />
            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full rounded-xl border border-white/10 bg-bg-card/70 py-3 pl-11 pr-4 text-sm text-slate-100 outline-none transition focus:border-brand/60 focus:ring-2 focus:ring-brand/30"
            />
          </div>

          {error && (
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-sm text-red-400"
            >
              {error}
            </motion.p>
          )}

          <motion.button
            type="submit"
            disabled={loading}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand to-accent py-3 text-sm font-semibold text-white shadow-glow transition disabled:opacity-60"
          >
            {loading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              "Sign In"
            )}
          </motion.button>
        </form>
      </motion.div>
    </div>
  );
}
