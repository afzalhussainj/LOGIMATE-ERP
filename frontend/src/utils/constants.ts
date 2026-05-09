/**
 * App constants.
 */

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api';

export const ROUTES = {
  LOGIN: '/login',
  OWNER: '/owner',
  APP: '/app',
} as const;

export const STORAGE_KEYS = {
  THEME: 'theme',
} as const;
