/**
 * Chat Message Component
 *
 * LEARNING MODULE 6: AI CHAT WITH VERCEL AI SDK
 * ----------------------------------------------
 * This component renders individual chat messages.
 *
 * Key concepts:
 * 1. **Message types** - User vs Assistant messages
 * 2. **Conditional styling** - Different styles per role
 * 3. **Markdown rendering** - AI often responds with markdown
 *
 * File path: frontend/components/chat/ChatMessage.tsx
 */

"use client";

import { cn } from "@/lib/utils";
import type { Message } from "@ai-sdk/react";

interface ChatMessageProps {
  /** The message to display */
  message: Message;
}

/**
 * Renders a single chat message with appropriate styling
 *
 * LEARNING NOTE:
 * The Message type from 'ai' package has:
 * - id: unique identifier
 * - role: 'user' | 'assistant' | 'system'
 * - content: the message text
 * - createdAt: timestamp (optional)
 */
export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={cn(
        "flex w-full",
        isUser ? "justify-end" : "justify-start"
      )}
    >
      <div
        className={cn(
          "max-w-[80%] rounded-lg px-4 py-2",
          isUser
            ? "bg-blue-600 text-white"
            : "bg-gray-100 text-gray-900"
        )}
      >
        {/* Role indicator */}
        <div
          className={cn(
            "text-xs font-medium mb-1",
            isUser ? "text-blue-200" : "text-gray-500"
          )}
        >
          {isUser ? "You" : "Assistant"}
        </div>

        {/* Message content */}
        <div className="text-sm whitespace-pre-wrap">
          {message.content}
        </div>
      </div>
    </div>
  );
}
