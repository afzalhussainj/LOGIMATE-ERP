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
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, path: 'dashboard' },
  { id: 'operations', label: 'Operations', icon: FileText, path: 'operations/mawbs' },
  { id: 'reports', label: 'Reports', icon: BarChart3, path: 'reports/shipment-analytics' },
  { id: 'maintenance', label: 'Maintenance', icon: Settings, path: 'maintenance/system-config' },
  { id: 'process', label: 'Process', icon: RefreshCw, path: 'process/workflow' },
];

const PREFIX = '/app/air-export';

export function AirExportLayout() {
  const location = useLocation();
  const { isDark } = useTheme();

  if (location.pathname === PREFIX || location.pathname === `${PREFIX}/`) {
    return <Navigate to="dashboard" replace />;
  }

  const currentTab = TABS.find((tab) => location.pathname.includes(`${PREFIX}/${tab.id}`));

  return (
    <div className="flex flex-col h-full relative">
      <div className="absolute inset-0 pointer-events-none opacity-15">
        <img
          src={isDark ? '/svgs/air-import-pattern-dark.svg' : '/svgs/air-import-pattern-light.svg'}
          alt=""
          className="w-full h-full object-cover"
        />
      </div>

      <div className="relative z-10 flex flex-col">
        <div className="mb-8">
          <h1 className={`text-4xl font-serif font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
            Air Export
          </h1>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Export jobs, MAWB/HAWB consolidation, printable documents, and commission preview
          </p>
        </div>

        <div className={`border-b mb-8 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <nav className="flex space-x-8 -mb-px flex-wrap gap-y-2">
            {TABS.map((tab) => {
              const isActive = location.pathname.includes(`${PREFIX}/${tab.id}`);
              const Icon = tab.icon;
              return (
                <NavLink
                  key={tab.id}
                  to={`${PREFIX}/${tab.path}`}
                  className={`inline-flex items-center py-4 px-1 border-b-2 font-medium text-sm transition-all ${
                    isActive
                      ? isDark
                        ? 'border-emerald-400 text-emerald-400'
                        : 'border-emerald-600 text-emerald-600'
                      : isDark
                        ? 'border-transparent text-gray-400 hover:text-gray-300'
                        : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <Icon className={`mr-2 h-5 w-5 ${isActive ? '' : 'opacity-70'}`} />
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
                <>
                  <SideNavLink to={`${PREFIX}/dashboard`} label="Overview" />
                  <SideNavLink to={`${PREFIX}/dashboard/jobs-hint`} label="Jobs (Foundation)" />
                </>
              )}
              {currentTab?.id === 'operations' && (
                <>
                  <SideNavLink to={`${PREFIX}/operations/mawbs`} label="MAWBs" />
                  <SideNavLink to={`${PREFIX}/operations/hawbs`} label="HAWBs" />
                </>
              )}
              {currentTab?.id === 'reports' && (
                <>
                  <SideNavLink to={`${PREFIX}/reports/shipment-analytics`} label="Shipment Analytics" />
                  <SideNavLink to={`${PREFIX}/reports/commission`} label="Commission" />
                  <SideNavLink to={`${PREFIX}/reports/cost-analysis`} label="Cost Analysis" />
                  <SideNavLink to={`${PREFIX}/reports/performance`} label="Performance" />
                </>
              )}
              {currentTab?.id === 'maintenance' && (
                <>
                  <SideNavLink to={`${PREFIX}/maintenance/system-config`} label="System Config" />
                  <SideNavLink to={`${PREFIX}/maintenance/audit-logs`} label="Audit Logs" />
                  <SideNavLink to={`${PREFIX}/maintenance/data-sync`} label="Data Sync" />
                </>
              )}
              {currentTab?.id === 'process' && (
                <>
                  <SideNavLink to={`${PREFIX}/process/workflow`} label="Workflow" />
                  <SideNavLink to={`${PREFIX}/process/automation`} label="Automation" />
                  <SideNavLink to={`${PREFIX}/process/notifications`} label="Notifications" />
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
            ? 'bg-emerald-900/30 text-emerald-400'
            : 'bg-emerald-50 text-emerald-800'
          : isDark
            ? 'text-gray-400 hover:bg-gray-700/50'
            : 'text-gray-600 hover:bg-gray-50'
      }`}
    >
      {label}
    </NavLink>
  );
}
