import React, { useState } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import {
  Anchor,
  BarChart3,
  Bot,
  Briefcase,
  ClipboardList,
  Landmark,
  LayoutDashboard,
  LogOut,
  Menu,
  Plane,
  Send,
  Settings,
  Ship,
  Truck,
  Warehouse,
  Wallet,
} from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { authApi } from '@/api/auth';
import { ROUTES } from '@/utils/constants';
import { LogimateLogo } from '@/components/logo';

interface Module {
  id: string;
  label: string;
  icon: React.FC<{ className?: string }>;
  /** Default navigation target */
  route: string;
  /** Prefix for sidebar active state when route is deeper than module root */
  activePath?: string;
  description: string;
}

const TENANT_MODULES: Module[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
    route: '/app/dashboard',
    activePath: '/app/dashboard',
    description: 'Live KPIs and profitability snapshot',
  },
  {
    id: 'reporting',
    label: 'Reporting',
    icon: BarChart3,
    route: '/app/reporting/financial',
    activePath: '/app/reporting',
    description: 'Financial statements, operational roll-ups, audit trail',
  },
  {
    id: 'air-import',
    label: 'Air Import',
    icon: Plane,
    route: '/app/air-import/dashboard',
    activePath: '/app/air-import',
    description: 'Manage air import shipments and documentation',
  },
  {
    id: 'air-export',
    label: 'Air Export',
    icon: Send,
    route: '/app/air-export/dashboard',
    activePath: '/app/air-export',
    description: 'Plan export jobs, MAWB/HAWB, documents, and commissions',
  },
  {
    id: 'sea-import',
    label: 'Sea Import',
    icon: Anchor,
    route: '/app/sea-import/dashboard',
    activePath: '/app/sea-import',
    description: 'Ocean import bookings, MBL/HBL, containers, and demurrage',
  },
  {
    id: 'sea-export',
    label: 'Sea Export',
    icon: Ship,
    route: '/app/sea-export/dashboard',
    activePath: '/app/sea-export',
    description: 'Export bookings, BL stack, load plans, and consolidated invoicing',
  },
  {
    id: 'warehouse',
    label: 'Warehouse',
    icon: Warehouse,
    route: '/app/warehouse/stock',
    activePath: '/app/warehouse',
    description: 'Inbound/outbound inventory by job, locations, transfers, and adjustments',
  },
  {
    id: 'trucking',
    label: 'Trucking',
    icon: Truck,
    route: '/app/trucking/trips',
    activePath: '/app/trucking',
    description: 'Trips by job and container, drivers, vehicles, milestones, and operational finance links',
  },
  {
    id: 'custom-clearance',
    label: 'Custom Clearance',
    icon: ClipboardList,
    route: '/app/custom-clearance/dashboard',
    activePath: '/app/custom-clearance',
    description: 'Record clearance references, GDs, challans, and costing (no customs filing)',
  },
  {
    id: 'foundation',
    label: 'Operations Foundation',
    icon: Briefcase,
    route: '/app/foundation/jobs',
    description: 'Party master and job core foundation',
  },
  {
    id: 'opfinance',
    label: 'Operational finance',
    icon: Wallet,
    route: '/app/opfinance/expenses',
    description: 'Shared expenses, invoices, debit/credit notes, profitability',
  },
  {
    id: 'accounts',
    label: 'Accounts',
    icon: Landmark,
    route: '/app/accounts/chart',
    description: 'General ledger, vouchers, and financial reporting',
  },
];

const CHATBOT_MODULE: Module = {
  id: 'chatbot',
  label: 'AI Assistant',
  icon: Bot,
  route: '/app/chatbot',
  activePath: '/app/chatbot',
  description: 'Ask questions and perform operations via natural language',
};

export function TenantApp() {
  const location = useLocation();
  const { user, clearSession } = useAuth();
  const { isDark } = useTheme();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } finally {
      clearSession();
      window.location.href = ROUTES.LOGIN;
    }
  };

  const isModuleActive = (modulePath: string) => {
    return location.pathname.startsWith(modulePath);
  };

  const isRolesPermissionsRoute = location.pathname.startsWith('/app/settings/roles-permissions');

  return (
    <div className={`flex h-screen overflow-hidden relative ${isDark ? 'bg-black' : 'bg-white'}`}>
      <div
        className="absolute inset-0 z-0 pointer-events-none bg-cover bg-center bg-no-repeat transition-all duration-500 opacity-30"
        style={{
          backgroundImage: `url('/svgs/map-background.svg')`,
          filter: isDark
            ? 'none'
            : 'invert(1) hue-rotate(180deg) brightness(1.2) saturate(0.8)',
        }}
      />

      <div className="relative z-10 flex w-full">
        <aside
          className={`flex flex-col border-r transition-all duration-300 relative ${
            isDark ? 'border-gray-900 bg-gray-950' : 'border-gray-200 bg-white'
          } ${sidebarOpen ? 'w-64' : 'w-24'}`}
        >
          <div
            className={`relative border-b ${isDark ? 'border-gray-800' : 'border-gray-200'} flex items-center justify-center`}
            style={{ height: '6.45rem' }}
          >
            {sidebarOpen ? (
              <div className={`relative z-[2] px-4 py-2 ${isDark ? 'bg-gray-950' : 'bg-white'}`}>
                <LogimateLogo />
              </div>
            ) : (
              <div className={`relative z-[2] h-20 px-4 flex items-center justify-center ${isDark ? 'bg-gray-950' : 'bg-white'}`}>
                <img src="/svgs/logo-symbol.svg" alt="Logimate" className="h-full dark:invert dark:hue-rotate-180" />
              </div>
            )}

            <button
              type="button"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="absolute -right-4 top-8 z-[1] h-10 w-10 flex items-center justify-center transition-transform duration-200 hover:scale-105 group"
              title={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
            >
              <span
                aria-hidden="true"
                className={`absolute inset-0 -z-10 rotate-45 rounded-[10px] border-2 shadow-lg transition-all duration-200 ${
                  isDark
                    ? 'border-[#818cf8]/70 bg-gradient-to-br from-[#818cf8] to-[#6366f1] group-hover:shadow-[0_0_20px_rgba(129,140,248,0.4)]'
                    : 'border-[#6366f1]/60 bg-gradient-to-br from-[#818cf8] to-[#bfdbfe] group-hover:shadow-[0_0_20px_rgba(99,102,241,0.3)]'
                }`}
              />
              <Menu className="h-4 w-4 text-white ml-6 drop-shadow-sm" strokeWidth={2.5} />
              <span className="sr-only">Toggle menu</span>
            </button>
          </div>

          <nav className="flex-1 p-3 space-y-2 overflow-y-auto">
            <div className={`text-xs font-semibold uppercase tracking-wider ${isDark ? 'text-gray-500' : 'text-gray-600'} px-3 py-2`}>
              {sidebarOpen && 'Modules'}
            </div>
            {TENANT_MODULES.map((module) => {
              const isActive = isModuleActive(module.activePath ?? module.route);
              return (
                <Link
                  key={module.id}
                  to={module.route}
                  className={`flex items-center ${sidebarOpen ? 'gap-3 px-3' : 'justify-center px-0'} py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? isDark
                        ? 'bg-indigo-900/30 text-indigo-300'
                        : 'bg-indigo-50 text-indigo-600'
                      : isDark
                        ? 'text-gray-400 hover:bg-gray-800'
                        : 'text-gray-700 hover:bg-gray-100'
                  }`}
                  title={!sidebarOpen ? module.label : undefined}
                >
                  <module.icon className={`flex-shrink-0 ${sidebarOpen ? 'h-5 w-5' : 'h-6 w-6'}`} />
                  {sidebarOpen && module.label}
                </Link>
              );
            })}

            <div className={`mt-4 pt-4 border-t ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
              <div className={`text-xs font-semibold uppercase tracking-wider ${isDark ? 'text-gray-500' : 'text-gray-600'} px-3 py-2`}>
                {sidebarOpen && 'Administration'}
              </div>
              {/* AI Assistant link */}
              <Link
                to={CHATBOT_MODULE.route}
                className={`flex items-center ${sidebarOpen ? 'gap-3 px-3' : 'justify-center px-0'} py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isModuleActive(CHATBOT_MODULE.activePath ?? CHATBOT_MODULE.route)
                    ? isDark
                      ? 'bg-indigo-900/30 text-indigo-300'
                      : 'bg-indigo-50 text-indigo-600'
                    : isDark
                      ? 'text-gray-400 hover:bg-gray-800'
                      : 'text-gray-700 hover:bg-gray-100'
                }`}
                title={!sidebarOpen ? CHATBOT_MODULE.label : undefined}
              >
                <CHATBOT_MODULE.icon className={`flex-shrink-0 ${sidebarOpen ? 'h-5 w-5' : 'h-6 w-6'}`} />
                {sidebarOpen && CHATBOT_MODULE.label}
              </Link>
              <Link
                to="/app/settings"
                className={`flex items-center ${sidebarOpen ? 'gap-3 px-3' : 'justify-center px-0'} py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  location.pathname.startsWith('/app/settings')
                    ? isDark
                      ? 'bg-indigo-900/30 text-indigo-300'
                      : 'bg-indigo-50 text-indigo-600'
                    : isDark
                      ? 'text-gray-400 hover:bg-gray-800'
                      : 'text-gray-700 hover:bg-gray-100'
                }`}
                title={!sidebarOpen ? 'Settings' : undefined}
              >
                <Settings className={`flex-shrink-0 ${sidebarOpen ? 'h-5 w-5' : 'h-6 w-6'}`} />
                {sidebarOpen && 'Settings'}
              </Link>
            </div>
          </nav>

          <div className={`p-4 border-t ${isDark ? 'border-gray-800 bg-gray-900/50' : 'border-gray-200 bg-gray-50/80'} space-y-3`}>
            {sidebarOpen && (
              <>
                <div className={`px-3 py-2 rounded-lg text-xs ${isDark ? 'bg-gray-700/50' : 'bg-gray-100'}`}>
                  <p className={`text-xs ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>Logged in as</p>
                  <p className={`font-medium truncate ${isDark ? 'text-white' : 'text-gray-900'}`}>
                    {user?.email?.split('@')[0] || 'User'}
                  </p>
                </div>
              </>
            )}
            <button
              onClick={handleLogout}
              className={`w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isDark ? 'hover:bg-red-900/20 text-red-400' : 'hover:bg-red-50 text-red-600'
              }`}
              title={!sidebarOpen ? 'Logout' : undefined}
            >
              <LogOut className="h-4 w-4 flex-shrink-0" />
              {sidebarOpen && 'Logout'}
            </button>
          </div>
        </aside>

        <div className="flex-1 flex flex-col overflow-hidden">
          <header className={`border-b flex items-center px-8 shadow-sm ${isDark ? 'border-indigo-900/40 bg-indigo-950/20 backdrop-blur' : 'border-indigo-200/50 bg-indigo-50/40 backdrop-blur'}`} style={{ height: '6.45rem' }}>
            <div className="flex items-center gap-2">
              <LayoutDashboard className={`h-5 w-5 ${isDark ? 'text-indigo-300' : 'text-indigo-600'}`} />
              <span className={`text-sm font-semibold ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                Tenant Portal
              </span>
            </div>
          </header>

          <main className={`flex-1 ${isRolesPermissionsRoute ? 'overflow-hidden' : 'overflow-auto'} p-8 ${isDark ? 'text-white' : 'text-gray-900'}`}>
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
