import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { darkTokens, lightTokens, type DesignTokens, type ThemeMode } from './tokens';

interface ThemeContextValue {
  mode: ThemeMode;
  tokens: DesignTokens;
  toggle: () => void;
  setMode: (mode: ThemeMode) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>(() => {
    const stored = localStorage.getItem('meetingai-theme');
    return stored === 'light' ? 'light' : 'dark';
  });

  useEffect(() => {
    localStorage.setItem('meetingai-theme', mode);
    document.documentElement.classList.toggle('dark', mode === 'dark');
  }, [mode]);

  const tokens = mode === 'dark' ? darkTokens : lightTokens;

  return (
    <ThemeContext.Provider value={{ mode, tokens, toggle: () => setMode(mode === 'dark' ? 'light' : 'dark'), setMode }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be used within ThemeProvider');
  return ctx;
}
