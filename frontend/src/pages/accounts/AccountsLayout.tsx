import { NavLink, Outlet } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

const links = [
  { to: '/app/accounts/chart', label: 'Chart of accounts' },
  { to: '/app/accounts/vouchers', label: 'Vouchers' },
  { to: '/app/accounts/ledger', label: 'Ledger' },
  { to: '/app/accounts/trial-balance', label: 'Trial balance' },
  { to: '/app/accounts/cheques', label: 'Cheques' },
];

export function AccountsLayout() {
  const { isDark } = useTheme();

  return (
    <div className="space-y-6">
      <div>
        <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Accounts</h1>
        <p className={`mt-1 text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Chart of accounts, vouchers, ledger reporting, and cheque tracking.
        </p>
      </div>

      <nav
        className={`flex flex-wrap gap-2 border-b pb-3 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
      >
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? isDark
                    ? 'bg-indigo-900/40 text-indigo-200'
                    : 'bg-indigo-100 text-indigo-800'
                  : isDark
                    ? 'text-gray-400 hover:bg-gray-800'
                    : 'text-gray-700 hover:bg-gray-100'
              }`
            }
          >
            {l.label}
          </NavLink>
        ))}
      </nav>

      <Outlet />
    </div>
  );
}
