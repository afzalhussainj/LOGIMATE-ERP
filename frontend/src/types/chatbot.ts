export type MessageState =
  | 'info'
  | 'thinking'
  | 'permission_denied'
  | 'missing_info'
  | 'confirm_required'
  | 'completed'
  | 'failed';

export interface MissingField {
  name: string;
  label: string;
  hint: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  state: MessageState;
  action_type: string | null;
  extracted_fields: Record<string, string> | null;
  missing_fields: MissingField[] | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  message_count: number;
  last_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  messages: ChatMessage[];
  created_at: string;
  updated_at: string;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  reply: string;
  state: MessageState;
  action_type: string | null;
  missing_fields: MissingField[] | null;
  extracted_fields: Record<string, string> | null;
  confirmation_token: string | null;
  confirmation_summary: string | null;
}

export interface ConfirmResponse {
  conversation_id: string;
  message_id: string;
  state: MessageState;
  reply: string;
  action_type: string | null;
  entity_id: string | null;
}
