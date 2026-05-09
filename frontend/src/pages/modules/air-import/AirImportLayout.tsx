import React from 'react';
import { NavLink, Outlet, Navigate, useLocation } from 'react-router-dom';
import { FileText, BarChart3, LayoutDashboard, Settings, RefreshCw } from 'lucide-react';
import { useTheme } from '@/hooks/useTheme';

interface TabConfig {
  id: string;
  label: string;
  icon: React.FC<{ className?: string }>;
  path: string;
}

const TABS: TabConfig[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
    path: 'dashboard',
  },
  {
    id: 'operations',
    label: 'Operations',
    icon: FileText,
    path: 'operations/mawbs',
  },
  {
    id: 'reports',
    label: 'Reports',
    icon: BarChart3,
    path: 'reports/shipment-analytics',
  },
  {
    id: 'maintenance',
    label: 'Maintenance',
    icon: Settings,
    path: 'maintenance/system-config',
  },
  {
    id: 'process',
    label: 'Process',
    icon: RefreshCw,
    path: 'process/workflow',
  },
];

export function AirImportLayout() {
  const location = useLocation();
  const { isDark } = useTheme();

  if (location.pathname === '/app/air-import' || location.pathname === '/app/air-import/') {
    return <Navigate to="dashboard" replace />;
  }

  const currentTab = TABS.find((tab) => location.pathname.includes(`/app/air-import/${tab.id}`));

  return (
    <div className="flex flex-col h-full relative">
      <div className="absolute inset-0 pointer-events-none opacity-20">
        <img
          src={isDark ? '/svgs/air-import-pattern-dark.svg' : '/svgs/air-import-pattern-light.svg'}
          alt=""
          className="w-full h-full object-cover"
        />
      </div>

      <div className="relative z-10 flex flex-col">
        <div className="mb-8">
          <h1
            className={`text-4xl font-serif font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}
          >
            Air Import
          </h1>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            MAWB/HAWB registration, cargo manifest, delivery orders, and job-linked finance
          </p>
        </div>

        <div className={`border-b mb-8 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <nav className="flex space-x-8 -mb-px flex-wrap gap-y-2">
            {TABS.map((tab) => {
              const isActive = location.pathname.includes(`/app/air-import/${tab.id}`);
              const Icon = tab.icon;
              return (
                <NavLink
                  key={tab.id}
                  to={`/app/air-import/${tab.path}`}
                  className={`inline-flex items-center py-4 px-1 border-b-2 font-medium text-sm transition-all ${
                    isActive
                      ? isDark
                        ? 'border-blue-400 text-blue-400'
                        : 'border-blue-600 text-blue-600'
                      : isDark
                        ? 'border-transparent text-gray-400 hover:text-gray-300'
                        : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <Icon
                    className={`mr-2 h-5 w-5 ${
                      isActive
                        ? isDark
                          ? 'text-blue-400'
                          : 'text-blue-600'
                        : isDark
                          ? 'text-gray-500'
                          : 'text-gray-400'
                    }`}
                  />
                  {tab.label}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="flex gap-8 flex-1">
          <aside className="w-56 flex-shrink-0">
            <nav className="space-y-1">
              {currentTab?.id === 'dashboard' && (
                <SideNavLink to="/app/air-import/dashboard" label="Overview" />
              )}
              {currentTab?.id === 'operations' && (
                <>
                  <SideNavLink to="/app/air-import/operations/mawbs" label="MAWBs" />
                  <SideNavLink to="/app/air-import/operations/hawbs" label="HAWBs" />
                </>
              )}
              {currentTab?.id === 'reports' && (
                <>
                  <SideNavLink to="/app/air-import/reports/shipment-analytics" label="Shipment Analytics" />
                  <SideNavLink to="/app/air-import/reports/cost-analysis" label="Cost Analysis" />
                  <SideNavLink to="/app/air-import/reports/performance" label="Performance" />
                </>
              )}
              {currentTab?.id === 'maintenance' && (
                <>
                  <SideNavLink to="/app/air-import/maintenance/system-config" label="System Config" />
                  <SideNavLink to="/app/air-import/maintenance/audit-logs" label="Audit Logs" />
                  <SideNavLink to="/app/air-import/maintenance/data-sync" label="Data Sync" />
                </>
              )}
              {currentTab?.id === 'process' && (
                <>
                  <SideNavLink to="/app/air-import/process/workflow" label="Workflow" />
                  <SideNavLink to="/app/air-import/process/automation" label="Automation" />
                  <SideNavLink to="/app/air-import/process/notifications" label="Notifications" />
                </>
              )}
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

function SideNavLink({ to, label }: { to: string; label: string }) {
  const location = useLocation();
  const isActive = location.pathname === to;
  const { isDark } = useTheme();

  return (
    <NavLink
      to={to}
      className={`block px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
        isActive
          ? isDark
            ? 'bg-blue-900/30 text-blue-400'
            : 'bg-blue-50 text-blue-700'
          : isDark
            ? 'text-gray-400 hover:bg-gray-700/50'
            : 'text-gray-600 hover:bg-gray-50'
      }`}
    >
      {label}
    </NavLink>
  );
}
