import { NavLink, Outlet } from 'react-router-dom';
import { Palette, Building2, Landmark, Users, ShieldCheck } from 'lucide-react';
import { useTheme } from '@/hooks/useTheme';
import { useAuthStore } from '@/store/authStore';

const TABS = [
  { to: 'branding', label: 'Theme', icon: Palette, ownerOnly: false },
  { to: 'organization', label: 'Organization', icon: Building2, ownerOnly: true },
  { to: 'finance', label: 'Finance', icon: Landmark, ownerOnly: true },
  { to: 'users', label: 'Users', icon: Users, ownerOnly: true },
  { to: 'roles-permissions', label: 'Roles & Permissions', icon: ShieldCheck, ownerOnly: true },
] as const;

export function SettingsLayout() {
  const { isDark } = useTheme();
  const { user } = useAuthStore();
  const isOwner = user?.account_type === 'TENANT_OWNER';

  return (
    <div className="max-w-7xl mx-auto w-full">
      <div className="mb-8">
        <h1 className={`font-serif text-4xl ${isDark ? 'text-white' : 'text-gray-900'}`}>Settings</h1>
        <p className={`mt-2 text-sm ${isDark ? 'text-gray-300' : 'text-gray-600'}`}>
          Manage tenant configuration, users, and access controls.
        </p>
      </div>

      <div className="flex flex-col lg:flex-row gap-6 lg:gap-8">
        <aside
          className={`w-full lg:w-64 shrink-0 rounded-xl border p-3 ${
            isDark ? 'border-indigo-500/20 bg-indigo-950/20' : 'border-indigo-200 bg-indigo-50/60'
          }`}
        >
          <nav className="flex flex-col space-y-1.5">
            {TABS.map((tab) => {
              const isDisabled = tab.ownerOnly && !isOwner;

              return isDisabled ? (
                <div
                  key={tab.to}
                  className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isDark ? 'text-gray-500 cursor-not-allowed' : 'text-gray-400 cursor-not-allowed'
                  }`}
                  title="This section is only available to tenant owners"
                >
                  <tab.icon className="h-4 w-4" />
                  <span>{tab.label}</span>
                </div>
              ) : (
                <NavLink
                  key={tab.to}
                  to={tab.to}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                      isActive
                        ? isDark
                          ? 'bg-indigo-500/25 text-indigo-200'
                          : 'bg-white text-indigo-700 border border-indigo-200'
                        : isDark
                          ? 'text-gray-300 hover:bg-gray-800/70'
                          : 'text-gray-700 hover:bg-white/80'
                    }`
                  }
                >
                  <tab.icon className="h-4 w-4" />
                  <span>{tab.label}</span>
                </NavLink>
              );
            })}
          </nav>
        </aside>

        <div className="flex-1 min-w-0">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
