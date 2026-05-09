
import { useTheme } from '@/hooks/useTheme';
import { Zap, Play, CheckCircle, Clock } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export function ProcessTab() {
  const { isDark } = useTheme();

  const workflows = [
    {
      id: 1,
      name: 'Import Verification',
      status: 'active',
      lastRun: '2024-02-20 14:30',
      nextRun: 'Every 4 hours',
    },
    {
      id: 2,
      name: 'Customs Documentation',
      status: 'active',
      lastRun: '2024-02-20 12:15',
      nextRun: 'On demand',
    },
    {
      id: 3,
      name: 'Cost Allocation',
      status: 'inactive',
      lastRun: '2024-02-19 16:45',
      nextRun: 'Paused',
    },
  ];

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            Workflow Management
          </h2>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Automate and manage air import processing workflows
          </p>
        </div>
        <Button>
          <Zap className="h-4 w-4 mr-2" />
          New Workflow
        </Button>
      </div>

      {/* Workflows List */}
      <div className="space-y-4">
        {workflows.map((workflow) => (
          <div
            key={workflow.id}
            className={`rounded-lg border p-6 ${
              isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-white'
            }`}
          >
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                {workflow.status === 'active' ? (
                  <div className="h-3 w-3 rounded-full bg-green-500 animate-pulse" />
                ) : (
                  <div className="h-3 w-3 rounded-full bg-gray-400" />
                )}
                <div>
                  <h3 className={`font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
                    {workflow.name}
                  </h3>
                  <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                    {workflow.status === 'active' ? 'Active' : 'Inactive'}
                  </p>
                </div>
              </div>
              <button className={`px-4 py-2 rounded-lg flex items-center gap-2 font-medium text-sm ${
                isDark
                  ? 'bg-blue-900/30 hover:bg-blue-900/50 text-blue-400'
                  : 'bg-blue-50 hover:bg-blue-100 text-blue-600'
              }`}>
                <Play className="h-4 w-4" />
                Run Now
              </button>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="flex items-center gap-2">
                <Clock className={`h-4 w-4 ${isDark ? 'text-gray-500' : 'text-gray-400'}`} />
                <div>
                  <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                    Last Run
                  </p>
                  <p className={`text-sm font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                    {workflow.lastRun}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className={`h-4 w-4 ${isDark ? 'text-gray-500' : 'text-gray-400'}`} />
                <div>
                  <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                    Frequency
                  </p>
                  <p className={`text-sm font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                    {workflow.nextRun}
                  </p>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Automation Stats */}
      <div className={`rounded-lg border p-6 mt-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <h3 className={`text-lg font-semibold mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>
          Automation Statistics
        </h3>
        <div className="grid grid-cols-3 gap-6">
          <div>
            <p className={`text-3xl font-bold ${isDark ? 'text-blue-400' : 'text-blue-600'}`}>
              847
            </p>
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Automated Tasks
            </p>
          </div>
          <div>
            <p className={`text-3xl font-bold ${isDark ? 'text-green-400' : 'text-green-600'}`}>
              99.2%
            </p>
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Success Rate
            </p>
          </div>
          <div>
            <p className={`text-3xl font-bold ${isDark ? 'text-purple-400' : 'text-purple-600'}`}>
              14.3h
            </p>
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Time Saved
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
