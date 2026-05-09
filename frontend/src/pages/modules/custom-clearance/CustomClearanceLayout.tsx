import { NavLink, Outlet, Navigate, useLocation } from 'react-router-dom';
import { ClipboardList, LayoutDashboard } from 'lucide-react';
import { useTheme } from '@/hooks/useTheme';

const PREFIX = '/app/custom-clearance';

export function CustomClearanceLayout() {
  const location = useLocation();
  const { isDark } = useTheme();

  if (location.pathname === PREFIX || location.pathname === `${PREFIX}/`) {
    return <Navigate to="dashboard" replace />;
  }

  const links = [
    { to: `${PREFIX}/dashboard`, label: 'Overview', icon: LayoutDashboard },
    { to: `${PREFIX}/operations/job-sheets`, label: 'Job sheets', icon: ClipboardList },
  ];

  return (
    <div className="flex flex-col h-full relative">
      <div className="absolute inset-0 pointer-events-none opacity-15">
        <img
          src={isDark ? '/svgs/air-import-pattern-dark.svg' : '/svgs/air-import-pattern-light.svg'}
          alt=""
          className="w-full h-full object-cover"
        />
      </div>

      <div className="relative z-10 flex flex-col gap-8 flex-1">
        <div>
          <h1 className={`text-4xl font-serif font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
            Custom clearance
          </h1>
          <p className={`text-sm max-w-3xl ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Record clearance references, GD notes, challans, and internal costing. This workflow tracks freight-forwarder
            clearance activity — use wording such as “Record clearance”; Logimate does not file customs declarations for you.
          </p>
        </div>

        <div className="flex gap-8 flex-1">
          <aside className="w-56 flex-shrink-0">
            <nav className="space-y-1">
              {links.map(({ to, label, icon: Icon }) => {
                const isActive = location.pathname.startsWith(to);
                return (
                  <NavLink
                    key={to}
                    to={to}
                    className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                      isActive
                        ? isDark
                          ? 'bg-emerald-900/30 text-emerald-400'
                          : 'bg-emerald-50 text-emerald-800'
                        : isDark
                          ? 'text-gray-400 hover:bg-gray-700/50'
                          : 'text-gray-600 hover:bg-gray-50'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    {label}
                  </NavLink>
                );
              })}
            </nav>
          </aside>

          <div
            className={`flex-1 rounded-xl border ${
              isDark ? 'border-gray-700 bg-gray-800/50' : 'border-gray-200 bg-white'
            } p-8 min-h-[600px]`}
          >
            <Outlet />
          </div>
        </div>
      </div>
    </div>
  );
}
