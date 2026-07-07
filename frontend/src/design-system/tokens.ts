export type ThemeMode = 'light' | 'dark';

export interface DesignTokens {
  colors: {
    primary: string;
    primaryHover: string;
    primaryActive: string;
    secondary: string;
    accent: string;
    background: string;
    surface: string;
    surfaceHover: string;
    surfaceActive: string;
    surfaceVariant: string;
    onSurface: string;
    onSurfaceVariant: string;
    onPrimary: string;
    outline: string;
    outlineVariant: string;
    error: string;
    errorContainer: string;
    onError: string;
    success: string;
    successContainer: string;
    warning: string;
    warningContainer: string;
    info: string;
    infoContainer: string;
    shadow: string;
    scrim: string;
  };
  typography: {
    fontFamily: string;
    fontFamilyMono: string;
    display: string;
    headline: string;
    title: string;
    titleSmall: string;
    body: string;
    bodySmall: string;
    label: string;
    labelSmall: string;
    caption: string;
    overline: string;
  };
  fontSize: Record<string, string>;
  fontWeight: Record<string, number>;
  spacing: Record<string, string>;
  radius: Record<string, string>;
  elevation: Record<string, string>;
  motion: {
    durationFast: string;
    durationNormal: string;
    durationSlow: string;
    easingStandard: string;
    easingEmphasized: string;
    easingDecelerate: string;
    easingAccelerate: string;
  };
  breakpoints: Record<string, string>;
  targetSize: { min: string };
}

export const darkTokens: DesignTokens = {
  colors: {
    primary: '#6c5ce7',
    primaryHover: '#7f70ea',
    primaryActive: '#5a4bd6',
    secondary: '#00b894',
    accent: '#0984e3',
    background: '#0a0a14',
    surface: '#13131f',
    surfaceHover: '#1c1c2e',
    surfaceActive: '#252538',
    surfaceVariant: '#1e1e30',
    onSurface: '#e8e8f0',
    onSurfaceVariant: '#9999b0',
    onPrimary: '#ffffff',
    outline: '#2a2a40',
    outlineVariant: '#1f1f33',
    error: '#ff5252',
    errorContainer: '#3d1111',
    onError: '#ffffff',
    success: '#4caf50',
    successContainer: '#0d2818',
    warning: '#ffb74d',
    warningContainer: '#3d2e0a',
    info: '#29b6f6',
    infoContainer: '#0a1f3d',
    shadow: 'rgba(0,0,0,0.5)',
    scrim: 'rgba(0,0,0,0.7)',
  },
  typography: {
    fontFamily: "'Inter', 'Segoe UI Variable', 'Segoe UI', system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
    fontFamilyMono: "'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'Consolas', monospace",
    display: '2.5rem',
    headline: '1.75rem',
    title: '1.25rem',
    titleSmall: '1rem',
    body: '0.875rem',
    bodySmall: '0.75rem',
    label: '0.8125rem',
    labelSmall: '0.6875rem',
    caption: '0.75rem',
    overline: '0.6875rem',
  },
  fontSize: {
    xs: '0.75rem',
    sm: '0.875rem',
    base: '1rem',
    lg: '1.125rem',
    xl: '1.25rem',
    '2xl': '1.5rem',
    '3xl': '1.875rem',
    '4xl': '2.5rem',
  },
  fontWeight: {
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
  },
  spacing: {
    '3xs': '2px',
    '2xs': '4px',
    xs: '8px',
    sm: '12px',
    md: '16px',
    lg: '24px',
    xl: '32px',
    '2xl': '48px',
    '3xl': '64px',
  },
  radius: {
    none: '0',
    xs: '4px',
    sm: '6px',
    md: '8px',
    lg: '12px',
    xl: '16px',
    '2xl': '24px',
    full: '9999px',
  },
  elevation: {
    0: 'none',
    1: '0 1px 2px rgba(0,0,0,0.3), 0 0 0 1px rgba(255,255,255,0.04)',
    2: '0 2px 8px rgba(0,0,0,0.35), 0 0 0 1px rgba(255,255,255,0.05)',
    4: '0 4px 16px rgba(0,0,0,0.4), 0 0 0 1px rgba(255,255,255,0.06)',
    8: '0 8px 32px rgba(0,0,0,0.45), 0 0 0 1px rgba(255,255,255,0.07)',
    16: '0 16px 64px rgba(0,0,0,0.5), 0 0 0 1px rgba(255,255,255,0.08)',
  },
  motion: {
    durationFast: '150ms',
    durationNormal: '250ms',
    durationSlow: '400ms',
    easingStandard: 'cubic-bezier(0.2, 0, 0, 1)',
    easingEmphasized: 'cubic-bezier(0.2, 0, 0, 1.4)',
    easingDecelerate: 'cubic-bezier(0, 0, 0, 1)',
    easingAccelerate: 'cubic-bezier(0.3, 0, 1, 1)',
  },
  breakpoints: {
    sm: '640px',
    md: '768px',
    lg: '1024px',
    xl: '1280px',
    '2xl': '1536px',
  },
  targetSize: { min: '24px' },
};

export const lightTokens: DesignTokens = {
  ...darkTokens,
  colors: {
    primary: '#5b4ed6',
    primaryHover: '#6c5ce7',
    primaryActive: '#4a3dc4',
    secondary: '#00a883',
    accent: '#0976d3',
    background: '#f5f5fa',
    surface: '#ffffff',
    surfaceHover: '#f0f0f5',
    surfaceActive: '#e8e8f0',
    surfaceVariant: '#eeeef5',
    onSurface: '#1a1a2e',
    onSurfaceVariant: '#666680',
    onPrimary: '#ffffff',
    outline: '#d0d0e0',
    outlineVariant: '#e0e0ee',
    error: '#d32f2f',
    errorContainer: '#ffebee',
    onError: '#ffffff',
    success: '#2e7d32',
    successContainer: '#e8f5e9',
    warning: '#f57c00',
    warningContainer: '#fff3e0',
    info: '#0288d1',
    infoContainer: '#e1f5fe',
    shadow: 'rgba(0,0,0,0.12)',
    scrim: 'rgba(0,0,0,0.4)',
  },
};

export const speakerColors = [
  '#6c5ce7', '#00b894', '#0984e3', '#e17055',
  '#fd79a8', '#fab1a0', '#74b9ff', '#a29bfe',
  '#55efc4', '#ffeaa7', '#dfe6e9', '#b2bec3',
];

export const priorityColors: Record<string, string> = {
  high: '#ff5252',
  medium: '#ffb74d',
  low: '#4caf50',
};

export const statusColors: Record<string, { fg: string; bg: string }> = {
  created: { fg: '#9999b0', bg: '#1e1e30' },
  processing: { fg: '#29b6f6', bg: '#0a1f3d' },
  recording: { fg: '#ff5252', bg: '#3d1111' },
  completed: { fg: '#4caf50', bg: '#0d2818' },
  error: { fg: '#ff5252', bg: '#3d1111' },
  paused: { fg: '#ffb74d', bg: '#3d2e0a' },
};
