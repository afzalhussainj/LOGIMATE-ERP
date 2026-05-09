import React from 'react';
import { Outlet, Navigate, useLocation } from 'react-router-dom';
import { FileText, BarChart3, Settings, RefreshCw } from 'lucide-react';
import { useTheme } from '@/hooks/useTheme';

interface TabConfig {
  id: string;
  label: string;
  icon: React.FC<{ className?: string }>;
  path: string;
}

const TABS: TabConfig[] = [
  {
    id: 'transactions',
    label: 'Transactions',
    icon: FileText,
    path: 'transactions/imports',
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

  // Redirect to first tab if at module root
  if (
    location.pathname === '/app/air-import' ||
    location.pathname === '/app/air-import/'
  ) {
    return <Navigate to="transactions/imports" replace />;
  }

  const currentTab = TABS.find((tab) =>
    location.pathname.includes(`/app/air-import/${tab.id}`)
  );

  return (
    <div className="flex flex-col h-full relative">
      {/* Background pattern */}
      <div className="absolute inset-0 pointer-events-none opacity-20">
        <img 
          src={isDark ? '/svgs/air-import-pattern-dark.svg' : '/svgs/air-import-pattern-light.svg'}
          alt=""
          className="w-full h-full object-cover"
        />
      </div>

      {/* Content */}
      <div className="relative z-10 flex flex-col">
        {/* Header */}
        <div className="mb-8">
          <h1 className={`text-4xl font-serif font-medium mb-2 ${
            isDark ? 'text-white' : 'text-gray-900'
          }`}>
            Air Import Module
          </h1>
          <p className={`text-sm ${
            isDark ? 'text-gray-400' : 'text-gray-600'
          }`}>
            Manage international air freight shipments, documentation, and tracking
          </p>
        </div>

        {/* Tabs */}
        <div className={`border-b mb-8 ${
          isDark ? 'border-gray-700' : 'border-gray-200'
        }`}>
          <nav className="flex space-x-8 -mb-px">
            {TABS.map((tab) => {
              const isActive = location.pathname.includes(
                `/app/air-import/${tab.id}`
              );
              const Icon = tab.icon;
              return (
                <a
                  key={tab.id}
                  href={`/app/air-import/${tab.path}`}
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
                  <Icon className={`mr-2 h-5 w-5 ${
                    isActive
                      ? isDark
                        ? 'text-blue-400'
                        : 'text-blue-600'
                      : isDark
                        ? 'text-gray-500'
                        : 'text-gray-400'
                  }`} />
                  {tab.label}
                </a>
              );
            })}
          </nav>
        </div>

        {/* Content Area */}
        <div className="flex gap-8 flex-1">
          {/* Side Navigation */}
          <aside className="w-56 flex-shrink-0">
            <nav className="space-y-1">
              {currentTab?.id === 'transactions' && (
                <>
                  <NavLink href="/app/air-import/transactions/imports" label="Imports" />
                  <NavLink href="/app/air-import/transactions/shipments" label="Shipments" />
                  <NavLink href="/app/air-import/transactions/customs" label="Customs Docs" />
                </>
              )}
              {currentTab?.id === 'reports' && (
                <>
                  <NavLink href="/app/air-import/reports/shipment-analytics" label="Shipment Analytics" />
                  <NavLink href="/app/air-import/reports/cost-analysis" label="Cost Analysis" />
                  <NavLink href="/app/air-import/reports/performance" label="Performance Metrics" />
                </>
              )}
              {currentTab?.id === 'maintenance' && (
                <>
                  <NavLink href="/app/air-import/maintenance/system-config" label="System Config" />
                  <NavLink href="/app/air-import/maintenance/audit-logs" label="Audit Logs" />
                  <NavLink href="/app/air-import/maintenance/data-sync" label="Data Sync" />
                </>
              )}
              {currentTab?.id === 'process' && (
                <>
                  <NavLink href="/app/air-import/process/workflow" label="Workflow" />
                  <NavLink href="/app/air-import/process/automation" label="Automation" />
                  <NavLink href="/app/air-import/process/notifications" label="Notifications" />
                </>
              )}
            </nav>
          </aside>

          {/* Main Content */}
          <div className={`flex-1 rounded-xl border ${
            isDark
              ? 'border-gray-700 bg-gray-800/50'
              : 'border-gray-200 bg-white'
          } p-8 min-h-[600px]`}>
            <Outlet />
          </div>
        </div>
      </div>
    </div>
  );
}

interface NavLinkProps {
  href: string;
  label: string;
}

function NavLink({ href, label }: NavLinkProps) {
  const location = useLocation();
  const isActive = location.pathname === href;
  const { isDark } = useTheme();

  return (
    <a
      href={href}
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
    </a>
  );
}
