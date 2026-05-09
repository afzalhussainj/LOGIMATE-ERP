import { useTheme } from '@/hooks/useTheme';
import { Plus, Filter } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

export function TransactionsTab() {
  const { isDark } = useTheme();

  const mockTransactions = [
    { id: 'TXN001', date: '2024-02-20', type: 'Import', status: 'Completed', amount: '$5,200' },
    { id: 'TXN002', date: '2024-02-19', type: 'Shipment', status: 'In Progress', amount: '$8,500' },
    { id: 'TXN003', date: '2024-02-18', type: 'Customs', status: 'Pending', amount: '$3,100' },
  ];

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            Imports
          </h2>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Manage and track your import transactions
          </p>
        </div>
        <Button>
          <Plus className="h-4 w-4 mr-2" />
          New Import
        </Button>
      </div>

      {/* Filters */}
      <div className={`mb-6 p-4 rounded-lg ${isDark ? 'bg-gray-700/50' : 'bg-gray-50'} flex gap-3`}>
        <div className="flex-1">
          <Input placeholder="Search imports..." />
        </div>
        <button className={`px-4 py-2 rounded-lg flex items-center gap-2 ${
          isDark ? 'bg-gray-600 hover:bg-gray-500' : 'bg-gray-200 hover:bg-gray-300'
        }`}>
          <Filter className="h-4 w-4" />
          Filter
        </button>
      </div>

      {/* Table */}
      <div className={`rounded-lg border overflow-hidden ${
        isDark ? 'border-gray-700' : 'border-gray-200'
      }`}>
        <table className="w-full">
          <thead className={isDark ? 'bg-gray-700/50' : 'bg-gray-50'}>
            <tr>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Transaction ID
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Date
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Type
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Status
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Amount
              </th>
            </tr>
          </thead>
          <tbody className={`divide-y ${isDark ? 'divide-gray-700' : 'divide-gray-200'}`}>
            {mockTransactions.map((txn) => (
              <tr key={txn.id} className={`hover:${isDark ? 'bg-gray-700/30' : 'bg-gray-50'}`}>
                <td className={`px-6 py-4 whitespace-nowrap font-medium ${
                  isDark ? 'text-blue-400' : 'text-blue-600'
                }`}>
                  {txn.id}
                </td>
                <td className={`px-6 py-4 whitespace-nowrap text-sm ${
                  isDark ? 'text-gray-300' : 'text-gray-700'
                }`}>
                  {txn.date}
                </td>
                <td className={`px-6 py-4 whitespace-nowrap text-sm ${
                  isDark ? 'text-gray-300' : 'text-gray-700'
                }`}>
                  {txn.type}
                </td>
                <td className={`px-6 py-4 whitespace-nowrap text-sm`}>
                  <span className={`px-3 py-1 rounded-full text-xs font-semibold ${
                    txn.status === 'Completed'
                      ? isDark
                        ? 'bg-green-900/30 text-green-400'
                        : 'bg-green-100 text-green-700'
                      : txn.status === 'In Progress'
                        ? isDark
                          ? 'bg-blue-900/30 text-blue-400'
                          : 'bg-blue-100 text-blue-700'
                        : isDark
                          ? 'bg-yellow-900/30 text-yellow-400'
                          : 'bg-yellow-100 text-yellow-700'
                  }`}>
                    {txn.status}
                  </span>
                </td>
                <td className={`px-6 py-4 whitespace-nowrap font-semibold ${
                  isDark ? 'text-gray-300' : 'text-gray-700'
                }`}>
                  {txn.amount}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
