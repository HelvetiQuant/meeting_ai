import {
  HashRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import TitleBar from "./components/TitleBar";
import Sidebar from "./components/Sidebar";
import LoginScreen from "./screens/LoginScreen";
import MeetingsScreen from "./screens/MeetingsScreen";
import LiveMeetingScreen from "./screens/LiveMeetingScreen";
import TasksScreen from "./screens/TasksScreen";
import InsightsScreen from "./screens/InsightsScreen";
import type { ReactNode } from "react";
import { useAuthStore } from "./store/authStore";

function RequireAuth({ children }: { children: ReactNode }) {
  const isAuth = useAuthStore((s) => s.isAuthenticated);
  return isAuth ? children : <Navigate to="/login" replace />;
}

function AnimatedRoutes() {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.25, ease: "easeInOut" }}
        className="h-full"
      >
        <Routes location={location}>
          <Route path="/meetings" element={<MeetingsScreen />} />
          <Route path="/live" element={<LiveMeetingScreen />} />
          <Route path="/tasks" element={<TasksScreen />} />
          <Route path="/insights" element={<InsightsScreen />} />
          <Route path="*" element={<Navigate to="/meetings" replace />} />
        </Routes>
      </motion.div>
    </AnimatePresence>
  );
}

function Shell() {
  return (
    <div className="flex flex-1 overflow-hidden">
      <Sidebar />
      <main className="aurora flex-1 overflow-hidden">
        <AnimatedRoutes />
      </main>
    </div>
  );
}

export default function App() {
  return (
    <HashRouter>
      <div className="flex h-screen flex-col">
        <TitleBar />
        <Routes>
          <Route path="/login" element={<LoginScreen />} />
          <Route
            path="/*"
            element={
              <RequireAuth>
                <Shell />
              </RequireAuth>
            }
          />
        </Routes>
      </div>
    </HashRouter>
  );
}
