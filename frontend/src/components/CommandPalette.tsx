import { useState, useEffect, useRef, useCallback } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  Search, ArrowRight, LayoutDashboard, FolderOpen, Mic,
  Settings, CheckSquare, Lightbulb, Network, Shield,
} from 'lucide-react';

interface CommandItem {
  id: string;
  label: string;
  icon: React.ReactNode;
  action: () => void;
  section: string;
  keywords?: string;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

export function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const items: CommandItem[] = [
    { id: 'nav-dashboard', label: 'Go to Dashboard', icon: <LayoutDashboard size={16} />, section: 'Navigation', action: () => navigate('/dashboard') },
    { id: 'nav-meetings', label: 'Go to Meetings', icon: <FolderOpen size={16} />, section: 'Navigation', action: () => navigate('/meetings') },
    { id: 'nav-live', label: 'Start Live Meeting', icon: <Mic size={16} />, section: 'Navigation', action: () => navigate('/live/new') },
    { id: 'nav-tasks', label: 'Go to Tasks', icon: <CheckSquare size={16} />, section: 'Navigation', action: () => navigate('/tasks') },
    { id: 'nav-insights', label: 'Go to Insights', icon: <Lightbulb size={16} />, section: 'Navigation', action: () => navigate('/insights') },
    { id: 'nav-knowledge', label: 'Open Knowledge Graph', icon: <Network size={16} />, section: 'Navigation', action: () => navigate('/knowledge') },
    { id: 'nav-settings', label: 'Open Settings', icon: <Settings size={16} />, section: 'Navigation', action: () => navigate('/settings') },
    { id: 'nav-privacy', label: 'Privacy Dashboard', icon: <Shield size={16} />, section: 'Navigation', action: () => navigate('/privacy') },
  ];

  const filtered = items.filter((item) => {
    const q = query.toLowerCase();
    return (
      item.label.toLowerCase().includes(q) ||
      item.section.toLowerCase().includes(q) ||
      item.keywords?.toLowerCase().includes(q)
    );
  });

  const sections = [...new Set(filtered.map((i) => i.section))];

  useEffect(() => {
    if (open) {
      setQuery('');
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIndex((i) => Math.min(i + 1, filtered.length - 1));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIndex((i) => Math.max(i - 1, 0));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        filtered[selectedIndex]?.action();
        onClose();
      } else if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [open, filtered, selectedIndex, onClose]);

  const handleGlobalShortcut = useCallback((e: KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
    }
  }, []);

  useEffect(() => {
    window.addEventListener('keydown', handleGlobalShortcut);
    return () => window.removeEventListener('keydown', handleGlobalShortcut);
  }, [handleGlobalShortcut]);

  let flatIndex = -1;

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-[200] flex items-start justify-center pt-[15vh] px-4"
        >
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
          <motion.div
            initial={{ opacity: 0, y: -20, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.96 }}
            transition={{ duration: 0.2, ease: [0.2, 0, 0, 1] }}
            className="relative w-full max-w-xl glass shadow-floating rounded-2xl overflow-hidden"
          >
            <div className="flex items-center gap-3 px-4 h-14 border-b border-[var(--color-outline)]">
              <Search size={18} className="text-[var(--color-on-surface-variant)]" />
              <input
                ref={inputRef}
                value={query}
                onChange={(e) => { setQuery(e.target.value); setSelectedIndex(0); }}
                placeholder="Type a command or search..."
                className="flex-1 bg-transparent text-sm text-[var(--color-on-surface)] placeholder:text-[var(--color-on-surface-variant)] focus:outline-none"
              />
              <kbd className="px-2 h-6 rounded bg-[var(--color-surface-hover)] text-[10px] font-mono text-[var(--color-on-surface-variant)]">ESC</kbd>
            </div>

            <div className="max-h-[400px] overflow-y-auto p-2">
              {filtered.length === 0 ? (
                <div className="py-12 text-center text-sm text-[var(--color-on-surface-variant)]">No results found</div>
              ) : (
                sections.map((section) => (
                  <div key={section} className="mb-1">
                    <div className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-[var(--color-on-surface-variant)]">
                      {section}
                    </div>
                    {filtered.filter((i) => i.section === section).map((item) => {
                      flatIndex++;
                      const idx = flatIndex;
                      const isSelected = idx === selectedIndex;
                      return (
                        <button
                          key={item.id}
                          onClick={() => { item.action(); onClose(); }}
                          onMouseEnter={() => setSelectedIndex(idx)}
                          className={`w-full flex items-center gap-3 px-3 h-10 rounded-lg text-sm transition-colors ${
                            isSelected
                              ? 'bg-[var(--color-primary)]/12 text-[var(--color-primary)]'
                              : 'text-[var(--color-on-surface)] hover:bg-[var(--color-surface-hover)]'
                          }`}
                        >
                          {item.icon}
                          <span className="flex-1 text-left">{item.label}</span>
                          {isSelected && <ArrowRight size={14} />}
                        </button>
                      );
                    })}
                  </div>
                ))
              )}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
