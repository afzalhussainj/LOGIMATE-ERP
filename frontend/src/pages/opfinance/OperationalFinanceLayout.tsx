import { NavLink, Outlet } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

const links = [
  { to: '/app/opfinance/expenses', label: 'Expenses' },
  { to: '/app/opfinance/invoices', label: 'Invoices' },
  { to: '/app/opfinance/debit-notes', label: 'Debit notes' },
  { to: '/app/opfinance/credit-notes', label: 'Credit notes' },
  { to: '/app/opfinance/profitability', label: 'Profitability' },
];

export function OperationalFinanceLayout() {
  const { isDark } = useTheme();

  return (
    <div className="space-y-6">
      <div>
        <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Operational finance</h1>
        <p className={`mt-1 text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Shared expenses, invoices, and customer notes linked to jobs and GL postings.
        </p>
      </div>

      <nav className={`flex flex-wrap gap-2 border-b pb-3 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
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
