import { useTheme } from '@/hooks/useTheme';

export function SMEsPage() {
  const { isDark } = useTheme();

  const smes = [
    { id: 1, name: 'Alice Johnson', email: 'alice@example.com', modules: 2, status: 'active' },
    { id: 2, name: 'Bob Smith', email: 'bob@example.com', modules: 3, status: 'active' },
    { id: 3, name: 'Carol Williams', email: 'carol@example.com', modules: 1, status: 'inactive' },
  ];

  return (
    <div>
      <div className="mb-8">
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
          Subject Matter Experts
        </h2>
        <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Manage and assign SMEs to your organization
        </p>
      </div>

      {/* SMEs Table */}
      <div className={`rounded-lg border overflow-hidden ${
        isDark ? 'border-gray-700' : 'border-gray-200'
      }`}>
        <table className="w-full">
          <thead className={isDark ? 'bg-gray-700/50' : 'bg-gray-50'}>
            <tr>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Name
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Email
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Modules
              </th>
              <th className={`px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                isDark ? 'text-gray-300' : 'text-gray-700'
              }`}>
                Status
              </th>
            </tr>
          </thead>
          <tbody className={`divide-y ${isDark ? 'divide-gray-700' : 'divide-gray-200'}`}>
            {smes.map((sme) => (
              <tr key={sme.id} className={`hover:${isDark ? 'bg-gray-700/30' : 'bg-gray-50'}`}>
                <td className={`px-6 py-4 font-medium ${isDark ? 'text-white' : 'text-gray-900'}`}>
                  {sme.name}
                </td>
                <td className={`px-6 py-4 text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                  {sme.email}
                </td>
                <td className={`px-6 py-4 text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                  {sme.modules}
                </td>
                <td className={`px-6 py-4 text-sm`}>
                  <span className={`px-3 py-1 rounded-full text-xs font-semibold ${
                    sme.status === 'active'
                      ? isDark
                        ? 'bg-green-900/30 text-green-400'
                        : 'bg-green-100 text-green-700'
                      : isDark
                        ? 'bg-gray-700 text-gray-400'
                        : 'bg-gray-200 text-gray-700'
                  }`}>
                    {sme.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
