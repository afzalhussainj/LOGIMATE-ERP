import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Bot, Loader2, Plus, Trash2 } from 'lucide-react';
import { chatbotApi } from '@/api/chatbot';
import type { ChatMessage as ChatMessageType, ConfirmResponse, MessageState } from '@/types/chatbot';
import { useTheme } from '@/hooks/useTheme';
import { ChatInput } from './ChatInput';
import { ChatMessage } from './ChatMessage';

interface PendingConfirmation {
  token: string;
  summary: string;
}

interface Props {
  conversationId: string | null;
  onConversationCreated: (id: string) => void;
}

export function ChatWindow({ conversationId, onConversationCreated }: Props) {
  const { isDark } = useTheme();
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);
  const [pendingConfirmation, setPendingConfirmation] = useState<PendingConfirmation | null>(null);
  const [currentConvId, setCurrentConvId] = useState<string | null>(conversationId);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Load existing conversation
  useEffect(() => {
    setCurrentConvId(conversationId);
    if (!conversationId) {
      setMessages([]);
      setPendingConfirmation(null);
      return;
    }
    chatbotApi.getConversation(conversationId).then((data) => {
      setMessages(data.messages);
      // Restore pending confirmation from last assistant message
      const last = [...data.messages].reverse().find((m) => m.role === 'assistant');
      if (last?.state === 'confirm_required') {
        // We don't have the token here — user must re-send
      }
    });
  }, [conversationId]);

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const addMessage = (msg: ChatMessageType) => {
    setMessages((prev) => [...prev, msg]);
  };

  const handleSend = useCallback(
    async (text: string) => {
      if (isLoading) return;

      const userMsg: ChatMessageType = {
        id: crypto.randomUUID(),
        role: 'user',
        content: text,
        state: 'info',
        action_type: null,
        extracted_fields: null,
        missing_fields: null,
        created_at: new Date().toISOString(),
      };
      addMessage(userMsg);

      const thinkingMsg: ChatMessageType = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: '',
        state: 'thinking',
        action_type: null,
        extracted_fields: null,
        missing_fields: null,
        created_at: new Date().toISOString(),
      };
      addMessage(thinkingMsg);
      setIsLoading(true);

      try {
        const res = await chatbotApi.sendMessage(text, currentConvId ?? undefined);

        if (!currentConvId && res.conversation_id) {
          setCurrentConvId(res.conversation_id);
          onConversationCreated(res.conversation_id);
        }

        if (res.state === 'confirm_required' && res.confirmation_token) {
          setPendingConfirmation({
            token: res.confirmation_token,
            summary: res.confirmation_summary ?? '',
          });
        } else {
          setPendingConfirmation(null);
        }

        const assistantMsg: ChatMessageType = {
          id: res.message_id,
          role: 'assistant',
          content: res.reply,
          state: res.state,
          action_type: res.action_type,
          extracted_fields: res.extracted_fields,
          missing_fields: res.missing_fields,
          created_at: new Date().toISOString(),
        };

        // Replace the thinking placeholder
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== thinkingMsg.id),
          assistantMsg,
        ]);
      } catch (err) {
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== thinkingMsg.id),
          {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: 'Something went wrong. Please try again.',
            state: 'failed' as MessageState,
            action_type: null,
            extracted_fields: null,
            missing_fields: null,
            created_at: new Date().toISOString(),
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [currentConvId, isLoading, onConversationCreated]
  );

  const handleConfirm = useCallback(
    async (token: string, confirmed: boolean) => {
      setIsConfirming(true);
      try {
        const res: ConfirmResponse = await chatbotApi.confirm(token, confirmed);
        setPendingConfirmation(null);
        addMessage({
          id: res.message_id,
          role: 'assistant',
          content: res.reply,
          state: res.state,
          action_type: res.action_type,
          extracted_fields: null,
          missing_fields: null,
          created_at: new Date().toISOString(),
        });
      } catch {
        addMessage({
          id: crypto.randomUUID(),
          role: 'assistant',
          content: 'Failed to process confirmation. Please try again.',
          state: 'failed' as MessageState,
          action_type: null,
          extracted_fields: null,
          missing_fields: null,
          created_at: new Date().toISOString(),
        });
      } finally {
        setIsConfirming(false);
      }
    },
    []
  );

  const isEmpty = messages.length === 0 && !isLoading;

  return (
    <div className={`flex flex-col h-full ${isDark ? 'bg-gray-900' : 'bg-white'}`}>
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {isEmpty && (
          <div className="h-full flex flex-col items-center justify-center gap-3 opacity-50">
            <Bot className="w-10 h-10" />
            <p className="text-sm text-center">
              Ask me to create a HAWB, check job profitability, list shipments, and more.
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            onConfirm={
              msg.state === 'confirm_required' && pendingConfirmation
                ? handleConfirm
                : undefined
            }
            confirmationToken={
              msg.state === 'confirm_required' ? pendingConfirmation?.token : null
            }
            confirmationSummary={
              msg.state === 'confirm_required' ? pendingConfirmation?.summary : null
            }
            isPending={isConfirming}
          />
        ))}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <ChatInput
        onSend={handleSend}
        disabled={isLoading || isConfirming}
        placeholder={
          pendingConfirmation
            ? 'Confirm or cancel the action above before sending a new message…'
            : 'Ask me anything about your operations…'
        }
      />
    </div>
  );
}
