import { useState } from 'react';
import { LogOut, LayoutDashboard, Users, Puzzle, Settings } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { authApi } from '@/api/auth';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '@/utils/constants';
import { Switch } from '@/components/ui/Switch';
import { SMEsPage } from '@/pages/owner-pages/SMEsPage';
import { ModulesPage } from '@/pages/owner-pages/ModulesPage';
import { SettingsPage } from '@/pages/owner-pages/SettingsPage';

const navItems = [
  { id: 'smes', label: 'SMEs', icon: Users },
  { id: 'modules', label: 'Modules', icon: Puzzle },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const;

export function OwnerDashboard() {
  const navigate = useNavigate();
  const { user, clearSession } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const [activeNav, setActiveNav] = useState<(typeof navItems)[number]['id']>('smes');

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } finally {
      clearSession();
      navigate(ROUTES.LOGIN, { replace: true });
    }
  };

  const ownerName = user?.email?.split('@')[0] ?? 'Owner';

  return (
    <div
      className={`min-h-screen flex transition-colors duration-300 overflow-hidden relative ${isDark ? 'bg-[#0f172a] text-white' : 'bg-gray-100 text-gray-900'}`}
    >
      {/* Background pattern */}
      <div className="absolute inset-0 pointer-events-none opacity-30">
        <img 
          src={isDark ? '/svgs/dashboard-pattern-dark.svg' : '/svgs/dashboard-pattern-light.svg'}
          alt=""
          className="w-full h-full object-cover"
        />
      </div>

      {/* Content */}
      <div className="relative z-10 flex w-full">
      {/* Sidebar */}
      <aside
        className={`w-64 shrink-0 flex flex-col border-r transition-colors duration-300 ${isDark ? 'border-gray-700 bg-[#0f172a]' : 'border-gray-200 bg-white'}`}
      >
        <div className="p-6 border-b border-gray-700/50 dark:border-gray-200/50">
          <div className="flex items-center gap-2">
            <LayoutDashboard className="h-8 w-8 text-indigo-400" />
            <span className="font-serif text-xl tracking-wide">LOGIMATE</span>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-1">
          {navItems.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setActiveNav(id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-left transition-colors duration-200 ${
                activeNav === id
                  ? isDark
                    ? 'bg-indigo-500/20 text-indigo-300'
                    : 'bg-indigo-100 text-indigo-700'
                  : isDark
                    ? 'text-gray-300 hover:bg-gray-800'
                    : 'text-gray-700 hover:bg-gray-100'
              }`}
            >
              <Icon className="h-5 w-5 shrink-0" />
              {label}
            </button>
          ))}
        </nav>

        <div className="p-4 border-t border-gray-700/50 dark:border-gray-200/50 space-y-4">
          <div className="flex items-center justify-between px-2">
            <span className="text-sm text-gray-500 dark:text-gray-400">Theme</span>
            <Switch checked={isDark} onCheckedChange={toggleTheme} isDark={isDark} />
          </div>
          <div
            className={`px-4 py-2 rounded-lg text-sm ${isDark ? 'bg-gray-800' : 'bg-gray-100'}`}
          >
            <span className="text-gray-500 dark:text-gray-400">Logged in as</span>
            <p className="font-medium truncate">{ownerName}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Logout
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 p-8 overflow-auto">
        <div className="max-w-6xl">
          {activeNav === 'smes' && <SMEsPage />}
          {activeNav === 'modules' && <ModulesPage />}
          {activeNav === 'settings' && <SettingsPage />}
        </div>
      </main>
      </div>
    </div>
  );
}
