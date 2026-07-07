import { NavLink, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  LayoutGrid,
  Mic,
  CheckSquare,
  Sparkles,
  LogOut,
} from "lucide-react";
import { useAuthStore } from "../store/authStore";

const NAV = [
  { to: "/meetings", label: "Meetings", icon: LayoutGrid },
  { to: "/live", label: "Live", icon: Mic },
  { to: "/tasks", label: "Tasks", icon: CheckSquare },
  { to: "/insights", label: "Insights", icon: Sparkles },
];

export default function Sidebar() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);

  return (
    <aside className="flex w-64 flex-col border-r border-white/5 bg-bg-soft/60 backdrop-blur-xl">
      {/* Avatar header */}
      <div className="flex flex-col items-center gap-2 px-6 py-8">
        <img src="/icons/logo-mark.png" alt="Aria" className="h-16 w-16 rounded-2xl" />
        <div className="text-center">
          <p className="text-sm font-semibold text-slate-100">Aria</p>
          <p className="text-xs text-slate-500">AI Meeting Assistant</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 space-y-1">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to}>
            {({ isActive }) => (
              <motion.div
                whileHover={{ x: 4 }}
                whileTap={{ scale: 0.97 }}
                className={`relative flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition ${
                  isActive
                    ? "text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {isActive && (
                  <motion.div
                    layoutId="nav-active"
                    className="absolute inset-0 rounded-xl bg-gradient-to-r from-brand/30 to-accent/20 border border-brand/40"
                    transition={{ type: "spring", stiffness: 380, damping: 30 }}
                  />
                )}
                <Icon size={18} className="relative z-10" />
                <span className="relative z-10">{label}</span>
              </motion.div>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User footer */}
      <div className="border-t border-white/5 p-4">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-brand to-accent text-sm font-bold">
            {user?.full_name?.[0]?.toUpperCase() ?? "U"}
          </div>
          <div className="flex-1 overflow-hidden">
            <p className="truncate text-sm font-medium text-slate-200">
              {user?.full_name ?? "User"}
            </p>
            <p className="truncate text-xs text-slate-500">{user?.email}</p>
          </div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="grid h-8 w-8 place-items-center rounded-lg text-slate-400 hover:bg-white/10 hover:text-red-400 transition"
            title="Logout"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
}
