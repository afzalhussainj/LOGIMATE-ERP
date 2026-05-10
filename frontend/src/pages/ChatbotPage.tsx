import React, { useEffect, useState } from 'react';
import { Bot, MessageSquarePlus, Trash2 } from 'lucide-react';
import { chatbotApi } from '@/api/chatbot';
import type { Conversation } from '@/types/chatbot';
import { ChatWindow } from '@/components/Chatbot/ChatWindow';
import { useTheme } from '@/hooks/useTheme';

export function ChatbotPage() {
  const { isDark } = useTheme();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [loadingConvs, setLoadingConvs] = useState(false);

  const loadConversations = async () => {
    setLoadingConvs(true);
    try {
      const data = await chatbotApi.listConversations();
      setConversations(data.results);
    } finally {
      setLoadingConvs(false);
    }
  };

  useEffect(() => {
    loadConversations();
  }, []);

  const handleConversationCreated = (id: string) => {
    setActiveId(id);
    loadConversations();
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await chatbotApi.deleteConversation(id);
    if (activeId === id) setActiveId(null);
    setConversations((prev) => prev.filter((c) => c.id !== id));
  };

  const handleNewChat = () => {
    setActiveId(null);
  };

  const sidebarItem = (conv: Conversation) => {
    const isActive = conv.id === activeId;
    return (
      <button
        key={conv.id}
        onClick={() => setActiveId(conv.id)}
        className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition-colors group relative flex items-start gap-2 ${
          isActive
            ? isDark
              ? 'bg-indigo-900/40 text-indigo-200'
              : 'bg-indigo-50 text-indigo-700'
            : isDark
              ? 'text-gray-400 hover:bg-gray-800'
              : 'text-gray-700 hover:bg-gray-100'
        }`}
      >
        <Bot className="w-4 h-4 flex-shrink-0 mt-0.5 opacity-60" />
        <span className="flex-1 truncate">
          {conv.title || 'New conversation'}
        </span>
        <button
          onClick={(e) => handleDelete(conv.id, e)}
          className={`flex-shrink-0 opacity-0 group-hover:opacity-70 hover:!opacity-100 transition-opacity ${
            isDark ? 'text-gray-400' : 'text-gray-500'
          }`}
          title="Delete conversation"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </button>
    );
  };

  return (
    <div className={`flex h-full rounded-xl overflow-hidden border ${
      isDark ? 'border-gray-800' : 'border-gray-200'
    }`}>
      {/* Sidebar */}
      <aside className={`w-64 flex-shrink-0 flex flex-col border-r ${
        isDark ? 'border-gray-800 bg-gray-950' : 'border-gray-200 bg-gray-50'
      }`}>
        <div className={`p-3 border-b ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <button
            onClick={handleNewChat}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium transition-colors"
          >
            <MessageSquarePlus className="w-4 h-4" />
            New Chat
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {loadingConvs ? (
            <p className={`text-xs text-center py-4 ${isDark ? 'text-gray-500' : 'text-gray-400'}`}>
              Loading…
            </p>
          ) : conversations.length === 0 ? (
            <p className={`text-xs text-center py-4 ${isDark ? 'text-gray-500' : 'text-gray-400'}`}>
              No conversations yet
            </p>
          ) : (
            conversations.map(sidebarItem)
          )}
        </div>

        <div className={`p-3 border-t ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-400'}`}>
            AI assistant powered by LOGIMATE
          </p>
        </div>
      </aside>

      {/* Chat area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className={`flex items-center gap-2 px-4 py-3 border-b ${
          isDark ? 'border-gray-800 bg-gray-900' : 'border-gray-200 bg-white'
        }`}>
          <Bot className={`w-5 h-5 ${isDark ? 'text-indigo-400' : 'text-indigo-600'}`} />
          <span className={`text-sm font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {activeId
              ? conversations.find((c) => c.id === activeId)?.title || 'Chat'
              : 'New Chat'}
          </span>
          <span className={`ml-auto text-xs ${isDark ? 'text-gray-500' : 'text-gray-400'}`}>
            All actions require your confirmation
          </span>
        </header>

        <ChatWindow
          conversationId={activeId}
          onConversationCreated={handleConversationCreated}
        />
      </div>
    </div>
  );
}
