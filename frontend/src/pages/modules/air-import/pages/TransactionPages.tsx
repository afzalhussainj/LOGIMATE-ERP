
import { useTheme } from '@/hooks/useTheme';
import { TransactionsTab } from '@/pages/modules/air-import/tabs/TransactionsTab';

export function ImportsPage() {
  return <TransactionsTab />;
}

export function ShipmentsPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Shipments
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Track and manage individual shipment details
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Shipment tracking features coming soon
        </p>
      </div>
    </div>
  );
}

export function CustomsPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Customs Documentation
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Manage customs forms and declarations
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Customs document management features coming soon
        </p>
      </div>
    </div>
  );
}
