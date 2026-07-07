import { create } from 'zustand';

export interface ToastNotification {
  id: string;
  type: 'success' | 'info' | 'warning' | 'error';
  title: string;
  message?: string;
  actionLabel?: string;
  actionFn?: () => void;
  createdAt: number;
}

interface NotificationState {
  toasts: ToastNotification[];
  history: ToastNotification[];
  show: (toast: Omit<ToastNotification, 'id' | 'createdAt'>) => void;
  dismiss: (id: string) => void;
  clearHistory: () => void;
}

export const useNotificationStore = create<NotificationState>((set) => ({
  toasts: [],
  history: [],

  show: (toast) => {
    const id = crypto.randomUUID();
    const fullToast: ToastNotification = { ...toast, id, createdAt: Date.now() };
    set((state) => ({
      toasts: [...state.toasts, fullToast],
      history: [fullToast, ...state.history].slice(0, 50),
    }));
    setTimeout(() => {
      set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) }));
    }, 5000);
  },

  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  clearHistory: () => set({ history: [] }),
}));
