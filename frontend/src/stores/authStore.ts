import { create } from 'zustand';
import type { User } from '@/types';
import { authApi } from '@/api';

interface AuthState {
  accessToken: string | null;
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  loadFromStorage: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  isLoading: false,

  login: async (email, password) => {
    set({ isLoading: true });
    const { data: tokens } = await authApi.token(email, password);
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
    const { data: me } = await authApi.me();
    set({ accessToken: tokens.access_token, user: me, isLoading: false });
  },

  register: async (email, password, fullName) => {
    set({ isLoading: true });
    await authApi.register({ email, password, full_name: fullName });
    const { data: tokens } = await authApi.token(email, password);
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
    const { data: me } = await authApi.me();
    set({ accessToken: tokens.access_token, user: me, isLoading: false });
  },

  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    set({ accessToken: null, user: null });
  },

  loadFromStorage: async () => {
    const token = localStorage.getItem('access_token');
    if (token) {
      set({ accessToken: token });
      try {
        const { data: me } = await authApi.me();
        set({ user: me });
      } catch {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        set({ accessToken: null, user: null });
      }
    }
  },
}));
