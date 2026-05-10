import { apiClient } from '@/api/client';
import type {
  ChatResponse,
  ConfirmResponse,
  Conversation,
  ConversationDetail,
} from '@/types/chatbot';

const BASE = '/tenant/chatbot';

export const chatbotApi = {
  sendMessage: async (message: string, conversationId?: string) =>
    apiClient
      .post<ChatResponse>(`${BASE}/chat`, {
        message,
        ...(conversationId ? { conversation_id: conversationId } : {}),
      })
      .then((r) => r.data),

  confirm: async (confirmationToken: string, confirmed: boolean) =>
    apiClient
      .post<ConfirmResponse>(`${BASE}/confirm`, {
        confirmation_token: confirmationToken,
        confirmed,
      })
      .then((r) => r.data),

  listConversations: async (page = 1) =>
    apiClient
      .get<{ count: number; results: Conversation[] }>(`${BASE}/conversations`, {
        params: { page },
      })
      .then((r) => r.data),

  getConversation: async (id: string) =>
    apiClient
      .get<ConversationDetail>(`${BASE}/conversations/${id}`)
      .then((r) => r.data),

  deleteConversation: async (id: string) =>
    apiClient.delete(`${BASE}/conversations/${id}`),
};
