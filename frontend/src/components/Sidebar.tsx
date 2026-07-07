import { NavLink, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  LayoutDashboard, FolderOpen, CheckSquare, Lightbulb,
  Network, Settings, Search, Mic, Shield,
} from 'lucide-react';
import { clsx } from 'clsx';

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/meetings', icon: FolderOpen, label: 'Meetings' },
  { to: '/live/new', icon: Mic, label: 'Live Meeting' },
  { to: '/tasks', icon: CheckSquare, label: 'Tasks' },
  { to: '/insights', icon: Lightbulb, label: 'Insights' },
  { to: '/knowledge', icon: Network, label: 'Knowledge Graph' },
  { to: '/search', icon: Search, label: 'Search' },
];

const bottomItems = [
  { to: '/privacy', icon: Shield, label: 'Privacy' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export function Sidebar() {
  const location = useLocation();

  return (
    <aside className="w-64 h-full shrink-0 z-10 flex flex-col bg-[var(--color-surface)] border-r border-[var(--color-outline)] electron-drag">
      {/* Logo */}
      <div className="h-12 flex items-center px-5 border-b border-[var(--color-outline)] electron-no-drag">
        <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-accent)] flex items-center justify-center">
          <Mic size={16} className="text-white" />
        </div>
        <span className="ml-2.5 text-sm font-bold tracking-tight">MeetingAI</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-3 px-2 overflow-y-auto electron-no-drag">
        {navItems.map((item) => (
          <SidebarLink key={item.to} {...item} active={location.pathname === item.to} />
        ))}
      </nav>

      {/* Bottom */}
      <div className="py-3 px-2 border-t border-[var(--color-outline)] electron-no-drag">
        {bottomItems.map((item) => (
          <SidebarLink key={item.to} {...item} active={location.pathname === item.to} />
        ))}
      </div>
    </aside>
  );
}

function SidebarLink({ to, icon: Icon, label, active }: { to: string; icon: typeof LayoutDashboard; label: string; active: boolean }) {
  return (
    <NavLink to={to} className="block">
      <motion.div
        whileHover={{ x: 2 }}
        whileTap={{ scale: 0.98 }}
        className={clsx(
          'flex items-center gap-3 px-3 h-10 rounded-lg text-sm font-medium transition-all relative',
          active
            ? 'bg-[var(--color-primary)]/12 text-[var(--color-primary)]'
            : 'text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-on-surface)]',
        )}
      >
        {active && (
          <motion.div
            layoutId="sidebar-active"
            className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 rounded-r-full bg-[var(--color-primary)]"
          />
        )}
        <Icon size={18} />
        {label}
      </motion.div>
    </NavLink>
  );
}
