import { apiClient } from '@/api/client';
import type { LoginRequest, LoginResponse, SessionResponse } from '@/types/api';

export const authApi = {
  login: async (payload: LoginRequest) => {
    // Step 1: Get CSRF token first (this sets the csrftoken cookie)
    try {
      await apiClient.get('/auth/csrf/');
    } catch (error) {
      // Silently fail if CSRF token request fails
    }

    // Step 2: Login with CSRF token (automatically included in headers)
    const response = await apiClient.post<LoginResponse>('/auth/login/', payload);
    return response.data;
  },

  logout: async () => {
    await apiClient.post('/auth/logout/');
  },

  getMe: async () => {
    const response = await apiClient.get<SessionResponse>('/auth/me/');
    return response.data;
  },

  refresh: async () => {
    // CSRF protection has been exempted for this endpoint
    const response = await apiClient.post<{ access_token: string }>('/auth/refresh/');
    return response.data;
  },
};
