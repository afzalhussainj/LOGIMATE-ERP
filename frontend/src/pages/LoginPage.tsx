import { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { User, Lock, Eye, EyeOff, AlertCircle } from 'lucide-react';
import { LogimateLogo } from '@/components/logo';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { Checkbox } from '@/components/ui/Checkbox';
import { Switch } from '@/components/ui/Switch';
import { useTheme } from '@/hooks/useTheme';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/api/auth';
import { tenantApi } from '@/api/tenant';
import { ROUTES } from '@/utils/constants';

const loginSchema = z.object({
  email_or_username: z.string().min(1, 'Email or username is required'),
  password: z.string().min(1, 'Password is required'),
  remember_me: z.boolean().optional(),
});

type LoginFormData = z.infer<typeof loginSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isDark: isDarkTheme, setTheme } = useTheme();
  const setSession = useAuthStore((s) => s.setSession);

  const [showPassword, setShowPassword] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname;

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email_or_username: '', password: '', remember_me: false },
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDarkTheme);
  }, [isDarkTheme]);

  useEffect(() => {
    if (!submitError) return;

    const timer = setTimeout(() => {
      setSubmitError(null);
    }, 8000);

    return () => clearTimeout(timer);
  }, [submitError]);

  const showError = (message: string) => {
    setSubmitError(message);
  };

  const handleLogin = handleSubmit(async (data) => {
    setSubmitError(null);
    try {
      await authApi.login({
        email_or_username: data.email_or_username,
        password: data.password,
        remember_me: data.remember_me,
      });

      const session = await authApi.getMe();

      if (!session.user) {
        showError('Failed to load user session after login');
        return;
      }

      setSession(session.user, session.enabled_modules || [], session.permissions || []);

      if (typeof session.theme_dark_mode === 'boolean') {
        setTheme(session.theme_dark_mode ? 'dark' : 'light');
      } else {
        // Fallback while backend session payload is being rolled out.
        try {
          const settings = await tenantApi.getSettings();
          setTheme(settings.theme_dark_mode ? 'dark' : 'light');
        } catch {
          // Keep current theme if settings cannot be fetched here.
        }
      }

      if (session.user.account_type === 'PLATFORM_OWNER') {
        navigate(from ?? ROUTES.OWNER, { replace: true });
      } else {
        navigate(from ?? ROUTES.APP, { replace: true });
      }
    } catch (err: unknown) {
      let message = 'Login failed. Please try again.';
      
      if (err && typeof err === 'object') {
        const error = err as any;
        const status = error.response?.status;
        
        // Handle specific HTTP status codes
        if (status === 401 || status === 403) {
          message = 'Invalid email/username or password. Please try again.';
        } else if (error.response?.data?.detail) {
          message = error.response.data.detail;
        } else if (error.response?.data?.message) {
          message = error.response.data.message;
        } else if (error.message && !error.message.includes('status code')) {
          message = error.message;
        }
      }
      
      showError(message);
    }
  });

  return (
    <div
      className={`min-h-screen w-full relative overflow-hidden flex flex-col transition-colors duration-300 ${isDarkTheme ? 'bg-black' : 'bg-white'}`}
    >
      {submitError && (
        <div
          className="fixed top-5 left-5 z-50 w-[calc(100%-2.5rem)] max-w-lg p-5"
          role="alert"
        >
          <div className="flex items-center gap-4">
            <AlertCircle size={38} className="text-red-400 flex-shrink-0" />
            <div>
              <p className="text-red-100 text-base font-semibold">Authentication Failed</p>
              <p className="text-red-50 text-base mt-1">{submitError}</p>
            </div>
          </div>
        </div>
      )}

      {/* Background Map Image */}
      <div
        className={`absolute inset-0 z-0 pointer-events-none bg-cover bg-center bg-no-repeat transition-all duration-500`}
        style={{
          backgroundImage: `url("/svgs/map-background.svg")`,
          filter: isDarkTheme
            ? 'none'
            : 'invert(1) hue-rotate(180deg) brightness(1.2) saturate(0.8)',
        }}
      />

      {/* Main Content */}
      <main className="relative z-10 flex-grow flex flex-col items-center justify-center p-4 sm:p-6 lg:p-8 w-full max-w-7xl mx-auto">
        {/* Logo Section — airplane+curve, M-sign, slogan (Figma-aligned, dark/light) */}
        <div className="mb-8 relative">
          <LogimateLogo size="lg" />
        </div>

        <h2
          className={`font-serif text-4xl md:text-5xl mb-10 tracking-wide text-center transition-colors duration-300 ${isDarkTheme ? 'text-white' : 'text-gray-900'}`}
        >
          LOGIN
        </h2>

        <form onSubmit={handleLogin} className="w-full max-w-4xl mx-auto">

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 md:gap-8 mb-6">
            <div className="col-span-1">
              <Input
                type="text"
                placeholder="EMAIL OR USERNAME"
                icon={User}
                className="tracking-wider font-medium"
                error={errors.email_or_username?.message}
                {...register('email_or_username')}
              />
            </div>
            <div className="col-span-1">
              <Input
                type={showPassword ? 'text' : 'password'}
                placeholder="PASSWORD"
                icon={Lock}
                className="tracking-wider font-medium"
                error={errors.password?.message}
                rightElement={
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="focus:outline-none hover:text-gray-600 transition-colors"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                  </button>
                }
                {...register('password')}
              />
            </div>
          </div>

          <div className="flex items-center mb-12 pl-1">
            <Checkbox
              label="Remember Me"
              id="remember-me"
              isDark={isDarkTheme}
              {...register('remember_me')}
            />
          </div>

          <div className="flex flex-col items-center space-y-6">
            <Button
              type="submit"
              className="w-full max-w-sm text-lg py-4 shadow-[0_0_20px_rgba(129,140,248,0.3)] hover:shadow-[0_0_30px_rgba(129,140,248,0.5)]"
              isLoading={isSubmitting}
            >
              LOGIN
            </Button>

            <div className="text-center text-sm md:text-base">
              <a
                href="#"
                className={`transition-colors font-medium ${isDarkTheme ? 'text-[#38bdf8] hover:text-[#7dd3fc]' : 'text-blue-600 hover:text-blue-800'}`}
              >
                New here?
              </a>
              <span
                className={`ml-1 transition-colors duration-300 ${isDarkTheme ? 'text-gray-300' : 'text-gray-700'}`}
              >
                Buy Logimate to get your login access
              </span>
            </div>
          </div>
        </form>
      </main>

      <footer
        className={`relative z-10 w-full p-6 flex flex-col md:flex-row justify-between items-center gap-4 text-sm transition-colors duration-300 ${isDarkTheme ? 'text-gray-400' : 'text-gray-600'}`}
      >
        <div className="w-full md:w-1/3 order-2 md:order-1 text-center md:text-left opacity-0 pointer-events-none">
          Spacer
        </div>
        <div className="w-full md:w-1/3 order-1 md:order-2 text-center">
          © 2026 Logimate. All rights reserved.
        </div>
        <div className="w-full md:w-1/3 order-3 flex justify-center md:justify-end">
          <Switch
            checked={isDarkTheme}
            onCheckedChange={(checked) => setTheme(checked ? 'dark' : 'light')}
            label="Switch Theme"
            isDark={isDarkTheme}
          />
        </div>
      </footer>
    </div>
  );
}
