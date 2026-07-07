import { useState, useEffect } from 'react';
import { Search, Bell, Sun, Moon, Command } from 'lucide-react';
import { useTheme } from '@/design-system/ThemeProvider';
import { useAuthStore } from '@/stores/authStore';
import { useNotificationStore } from '@/stores/notificationStore';
import { Badge } from './Badge';

interface TopbarProps {
  onCommandPalette: () => void;
  onNotifications: () => void;
}

export function Topbar({ onCommandPalette, onNotifications }: TopbarProps) {
  const { mode, toggle } = useTheme();
  const { user } = useAuthStore();
  const { history } = useNotificationStore();
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <header className="h-12 flex items-center justify-between px-4 border-b border-[var(--color-outline)] bg-[var(--color-surface)] electron-drag">
      {/* Left: Title bar drag area */}
      <div className="flex items-center gap-3 min-w-0 electron-no-drag">
        <button
          onClick={onCommandPalette}
          className="flex items-center gap-2 h-8 px-3 rounded-lg bg-[var(--color-surface-hover)] text-[var(--color-on-surface-variant)] text-xs hover:bg-[var(--color-surface-active)] transition-colors min-w-0 shrink-0"
        >
          <Search size={14} />
          <span className="truncate">Search...</span>
          <kbd className="flex items-center gap-0.5 px-1.5 h-5 shrink-0 rounded bg-[var(--color-surface)] text-[10px] font-mono">
            <Command size={10} />K
          </kbd>
        </button>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-2 min-w-0 shrink-0 electron-no-drag">
        <span className="text-xs text-[var(--color-on-surface-variant)] tabular-nums hidden md:block">
          {now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}
        </span>

        <button
          onClick={toggle}
          className="w-8 h-8 flex items-center justify-center rounded-lg text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)] transition-colors"
          aria-label="Toggle theme"
        >
          {mode === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        <button
          onClick={onNotifications}
          className="relative w-8 h-8 flex items-center justify-center rounded-lg text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)] transition-colors"
          aria-label="Notifications"
        >
          <Bell size={16} />
          {history.length > 0 && (
            <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-[var(--color-error)]" />
          )}
        </button>

        <div className="w-px h-6 bg-[var(--color-outline)] mx-1" />

        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-full bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-accent)] flex items-center justify-center text-white text-xs font-bold">
            {user?.full_name?.[0]?.toUpperCase() || 'U'}
          </div>
          <span className="text-xs font-medium hidden md:block">{user?.full_name || 'User'}</span>
        </div>
      </div>
    </header>
  );
}
