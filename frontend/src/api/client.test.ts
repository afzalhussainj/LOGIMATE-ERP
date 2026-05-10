import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { getCsrfTokenFromCookie } from '@/utils/csrf';
import { apiClient } from '@/api/client';

function expireCsrfCookie() {
  document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
}

describe('getCsrfTokenFromCookie', () => {
  beforeEach(() => {
    expireCsrfCookie();
  });
  afterEach(() => {
    expireCsrfCookie();
  });

  it('returns token when csrftoken cookie is set', () => {
    document.cookie = 'csrftoken=abc123; path=/';
    expect(getCsrfTokenFromCookie()).toBe('abc123');
  });

  it('returns null when cookie missing', () => {
    expect(getCsrfTokenFromCookie()).toBeNull();
  });
});

describe('apiClient defaults', () => {
  it('uses credentials and JSON for tenant cookie auth', () => {
    expect(apiClient.defaults.withCredentials).toBe(true);
    expect(apiClient.defaults.headers['Content-Type']).toBe('application/json');
  });
});
