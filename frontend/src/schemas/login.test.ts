import { describe, it, expect } from 'vitest';
import { loginSchema } from '@/schemas/login';

describe('loginSchema', () => {
  it('rejects empty fields', () => {
    const r = loginSchema.safeParse({ email_or_username: '', password: '', remember_me: false });
    expect(r.success).toBe(false);
  });

  it('accepts minimal valid payload', () => {
    const r = loginSchema.safeParse({
      email_or_username: 'user@example.com',
      password: 'secret',
      remember_me: true,
    });
    expect(r.success).toBe(true);
  });
});
