import { describe, it, expect, beforeEach } from 'vitest';
import { getCsrfTokenFromCookie } from '@/utils/csrf';

describe('getCsrfTokenFromCookie', () => {
  beforeEach(() => {
    Object.defineProperty(document, 'cookie', {
      writable: true,
      value: '',
    });
  });

  it('returns null when csrftoken is absent', () => {
    document.cookie = 'other=1';
    expect(getCsrfTokenFromCookie()).toBeNull();
  });

  it('returns token value when csrftoken is present', () => {
    document.cookie = 'csrftoken=abc123def';
    expect(getCsrfTokenFromCookie()).toBe('abc123def');
  });
});
