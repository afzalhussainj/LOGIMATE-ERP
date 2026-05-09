import type { ReactNode } from 'react';
import { useTheme } from '@/hooks/useTheme';

interface SettingsCardProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
}

export function SettingsCard({ title, subtitle, children }: SettingsCardProps) {
  const { isDark } = useTheme();

  return (
    <section
      className={`rounded-2xl border p-6 md:p-8 shadow-sm ${
        isDark
          ? 'border-indigo-500/20 bg-gray-950/65 backdrop-blur text-gray-100'
          : 'border-indigo-200 bg-white text-gray-900'
      }`}
    >
      <header className="mb-6">
        <h2 className={`font-serif text-2xl tracking-wide ${isDark ? 'text-white' : 'text-gray-900'}`}>{title}</h2>
        {subtitle && <p className={`text-sm mt-1 ${isDark ? 'text-gray-300' : 'text-gray-600'}`}>{subtitle}</p>}
      </header>
      {children}
    </section>
  );
}

export function SettingsSkeleton() {
  const { isDark } = useTheme();

  return (
    <div className="space-y-3">
      <div className={`h-5 w-36 rounded animate-pulse ${isDark ? 'bg-gray-700/60' : 'bg-gray-200'}`} />
      <div className={`h-10 w-full rounded-lg animate-pulse ${isDark ? 'bg-gray-700/40' : 'bg-gray-100'}`} />
      <div className={`h-10 w-full rounded-lg animate-pulse ${isDark ? 'bg-gray-700/40' : 'bg-gray-100'}`} />
      <div className={`h-24 w-full rounded-lg animate-pulse ${isDark ? 'bg-gray-700/40' : 'bg-gray-100'}`} />
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  description: string;
}

export function EmptyState({ title, description }: EmptyStateProps) {
  const { isDark } = useTheme();

  return (
    <div
      className={`rounded-xl border border-dashed p-8 text-center ${
        isDark ? 'border-indigo-400/30 bg-indigo-950/10' : 'border-indigo-300/60 bg-indigo-50/60'
      }`}
    >
      <h3 className={`text-base font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{title}</h3>
      <p className={`text-sm mt-2 ${isDark ? 'text-gray-300' : 'text-gray-600'}`}>{description}</p>
    </div>
  );
}
