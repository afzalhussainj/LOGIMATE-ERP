import React from 'react';
import { AlertCircle, AlertTriangle, Bot, CheckCircle2, Info, Lock, User, XCircle } from 'lucide-react';
import type { ChatMessage as ChatMessageType } from '@/types/chatbot';
import { useTheme } from '@/hooks/useTheme';

interface Props {
  message: ChatMessageType;
  onConfirm?: (token: string, confirmed: boolean) => void;
  confirmationToken?: string | null;
  confirmationSummary?: string | null;
  isPending?: boolean;
}

const STATE_CONFIG = {
  info: { icon: null, color: '' },
  thinking: { icon: null, color: '' },
  permission_denied: { icon: Lock, color: 'text-red-400' },
  missing_info: { icon: AlertTriangle, color: 'text-yellow-400' },
  confirm_required: { icon: AlertCircle, color: 'text-blue-400' },
  completed: { icon: CheckCircle2, color: 'text-green-400' },
  failed: { icon: XCircle, color: 'text-red-400' },
};

export function ChatMessage({ message, onConfirm, confirmationToken, confirmationSummary, isPending }: Props) {
  const { isDark } = useTheme();
  const isUser = message.role === 'user';
  const stateConf = STATE_CONFIG[message.state] || STATE_CONFIG.info;
  const StateIcon = stateConf.icon;

  const bubbleBase = `max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed`;

  if (isUser) {
    return (
      <div className="flex justify-end gap-2 items-end">
        <div className={`${bubbleBase} ${isDark ? 'bg-indigo-600 text-white' : 'bg-indigo-500 text-white'}`}>
          {message.content}
        </div>
        <div className={`flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center ${isDark ? 'bg-gray-700' : 'bg-gray-200'}`}>
          <User className="w-4 h-4" />
        </div>
      </div>
    );
  }

  const assistantBubble = `${bubbleBase} ${isDark ? 'bg-gray-800 text-gray-100' : 'bg-gray-100 text-gray-800'}`;

  return (
    <div className="flex gap-2 items-end">
      <div className={`flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center ${isDark ? 'bg-indigo-900 text-indigo-300' : 'bg-indigo-100 text-indigo-600'}`}>
        <Bot className="w-4 h-4" />
      </div>

      <div className="flex flex-col gap-2 max-w-[80%]">
        {/* State badge */}
        {StateIcon && (
          <div className={`flex items-center gap-1 text-xs font-medium ${stateConf.color}`}>
            <StateIcon className="w-3.5 h-3.5" />
            <span>{message.state.replace(/_/g, ' ')}</span>
          </div>
        )}

        {/* Main bubble */}
        <div className={`${assistantBubble} whitespace-pre-wrap`}>
          {message.state === 'thinking' ? (
            <span className="flex gap-1 items-center">
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-current animate-bounce [animation-delay:0ms]" />
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-current animate-bounce [animation-delay:150ms]" />
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-current animate-bounce [animation-delay:300ms]" />
            </span>
          ) : (
            message.content
          )}
        </div>

        {/* Confirmation card */}
        {message.state === 'confirm_required' && onConfirm && confirmationToken && (
          <div className={`rounded-xl border p-3 flex flex-col gap-2 text-sm ${
            isDark ? 'border-blue-700 bg-blue-950/40' : 'border-blue-200 bg-blue-50'
          }`}>
            <p className={`font-medium ${isDark ? 'text-blue-300' : 'text-blue-700'}`}>
              Confirm action?
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => onConfirm(confirmationToken, true)}
                disabled={isPending}
                className="flex-1 rounded-lg bg-blue-600 hover:bg-blue-700 text-white py-1.5 text-xs font-medium transition-colors disabled:opacity-50"
              >
                {isPending ? 'Processing…' : 'Yes, proceed'}
              </button>
              <button
                onClick={() => onConfirm(confirmationToken, false)}
                disabled={isPending}
                className={`flex-1 rounded-lg border py-1.5 text-xs font-medium transition-colors disabled:opacity-50 ${
                  isDark ? 'border-gray-600 text-gray-300 hover:bg-gray-700' : 'border-gray-300 text-gray-600 hover:bg-gray-100'
                }`}
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {/* Missing fields list */}
        {message.state === 'missing_info' && message.missing_fields && (
          <div className={`rounded-xl border p-3 text-xs ${
            isDark ? 'border-yellow-700 bg-yellow-950/40' : 'border-yellow-200 bg-yellow-50'
          }`}>
            <p className={`font-medium mb-1.5 ${isDark ? 'text-yellow-300' : 'text-yellow-700'}`}>
              Please provide:
            </p>
            <ul className="space-y-1">
              {message.missing_fields.map((f) => (
                <li key={f.name} className={isDark ? 'text-yellow-200' : 'text-yellow-800'}>
                  <span className="font-medium">{f.label}</span>
                  {f.hint && <span className="ml-1 opacity-70">— {f.hint}</span>}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
