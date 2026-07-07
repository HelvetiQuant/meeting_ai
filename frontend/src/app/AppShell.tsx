import { useState, useEffect } from 'react';
import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { Sidebar } from '@/components/Sidebar';
import { Topbar } from '@/components/Topbar';
import { CommandPalette } from '@/components/CommandPalette';
import { NotificationContainer } from '@/components/NotificationContainer';
import { useAuthStore } from '@/stores/authStore';
import { useNotifications } from '@/components/NotificationContainer';
import { LoginScreen } from '@/features/auth/LoginScreen';
import { DashboardScreen } from '@/features/dashboard/DashboardScreen';
import { MeetingsListScreen } from '@/features/meetings/MeetingsListScreen';
import { MeetingDetailScreen } from '@/features/meetings/MeetingDetailScreen';
import { LiveMeetingScreen } from '@/features/live/LiveMeetingScreen';
import { MeetingOnboardingScreen } from '@/features/onboarding/MeetingOnboardingScreen';
import { TasksScreen } from '@/features/tasks/TasksScreen';
import { InsightsScreen } from '@/features/insights/InsightsScreen';
import { SettingsScreen } from '@/features/settings/SettingsScreen';

export function AppShell() {
  const { accessToken, loadFromStorage } = useAuthStore();
  const [cmdOpen, setCmdOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const navigate = useNavigate();
  const { show } = useNotifications();

  useEffect(() => {
    loadFromStorage();
  }, [loadFromStorage]);

  // Request microphone permission as soon as the app opens
  useEffect(() => {
    if (!accessToken) return;
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) return;
    navigator.mediaDevices.getUserMedia({ audio: true }).catch(() => {
      show({
        type: 'warning',
        title: 'Microphone access needed',
        message: 'Live recording requires microphone access. Please allow it when prompted.',
      });
    });
  }, [accessToken, show]);

  // Global Cmd+K
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  if (!accessToken) {
    return (
      <>
        <LoginScreen />
        <NotificationContainer />
      </>
    );
  }

  return (
    <div className="h-full w-full flex overflow-hidden">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Topbar onCommandPalette={() => setCmdOpen(true)} onNotifications={() => setNotifOpen(!notifOpen)} />
        <main className="flex-1 overflow-hidden bg-[var(--color-background)]">
          <Routes>
            <Route path="/dashboard" element={<DashboardScreen />} />
            <Route path="/meetings" element={<MeetingsListScreen />} />
            <Route path="/meetings/:meetingId" element={<MeetingDetailScreen />} />
            <Route path="/live/new" element={<MeetingOnboardingScreen />} />
            <Route path="/live/:meetingId" element={<LiveMeetingScreen />} />
            <Route path="/tasks" element={<TasksScreen />} />
            <Route path="/insights" element={<InsightsScreen />} />
            <Route path="/settings" element={<SettingsScreen />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </main>
      </div>

      <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} />
      <NotificationContainer />
    </div>
  );
}
