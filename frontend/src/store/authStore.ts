import { create } from 'zustand';
import type { User, Module } from '@/types/api';

interface AuthState {
  /** No longer storing access token in memory - using HTTP-only cookies */
  user: User | null;
  enabledModules: Module[];
  permissions: string[];
  isInitialized: boolean;
  setSession: (user: User, modules: Module[], permissions: string[]) => void;
  clearSession: () => void;
  setInitialized: (value: boolean) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  enabledModules: [],
  permissions: [],
  isInitialized: false,

  setSession: (user, enabledModules, permissions) => 
    set({ user, enabledModules, permissions }),

  clearSession: () => 
    set({ user: null, enabledModules: [], permissions: [] }),

  setInitialized: (isInitialized) => set({ isInitialized }),
}));
