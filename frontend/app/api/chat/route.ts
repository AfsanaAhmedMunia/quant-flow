/**
 * Chat API Route Handler
 *
 * LEARNING MODULE 6: AI CHAT WITH VERCEL AI SDK
 * ----------------------------------------------
 * This module teaches you how to build streaming AI chat in Next.js.
 *
 * Key concepts:
 * 1. **API Routes** - Server-side endpoints in Next.js
 * 2. **Streaming responses** - Send data as it's generated
 * 3. **Vercel AI SDK** - Simplifies AI integration
 * 4. **Edge Runtime** - Fast serverless functions
 *
 * Why Vercel AI SDK?
 * - Built-in streaming support
 * - Works with multiple AI providers (OpenAI, Anthropic, etc.)
 * - React hooks for easy frontend integration
 * - TypeScript support
 *
 * File path: frontend/app/api/chat/route.ts
 * See: frontend/LEARNING.md#module-6-ai-chat
 */

import { streamText, convertToCoreMessages } from "ai";
import { createOpenAI } from "@ai-sdk/openai";

/**
 * Use Edge Runtime for faster cold starts and streaming
 *
 * LEARNING NOTE:
 * Edge Runtime runs on Vercel's edge network (closer to users).
 * Benefits:
 * - Faster response times (lower latency)
 * - Built-in streaming support
 * - No cold starts like traditional serverless
 */
export const runtime = "edge";

/**
 * Create OpenAI-compatible client
 *
 * LEARNING NOTE:
 * The AI SDK supports multiple providers. We use createOpenAI
 * which works with OpenAI API or compatible services like:
 * - OpenAI (default)
 * - Azure OpenAI
 * - Local models via Ollama (OpenAI-compatible API)
 * - Other OpenAI-compatible endpoints
 */
const openai = createOpenAI({
  // Use environment variable for API key
  // For Ollama, you can use a local endpoint
  apiKey: process.env.OPENAI_API_KEY || "dummy-key-for-ollama",
  baseURL: process.env.OPENAI_BASE_URL || "https://api.openai.com/v1",
});

/**
 * System prompt that gives the AI context about Quant-Flow
 *
 * LEARNING NOTE:
 * A good system prompt:
 * 1. Defines the AI's role/persona
 * 2. Provides domain context
 * 3. Sets boundaries on what to discuss
 * 4. Specifies response format preferences
 */
const SYSTEM_PROMPT = `You are a helpful trading signal analyst assistant for Quant-Flow, a quantitative trading system for the Dhaka Stock Exchange (DSE).

You help users understand:
- Trading signals (BUY, SELL, HOLD) and their meanings
- Technical indicators (RSI, MACD, SMA, ADX, ATR)
- Signal confidence scores and how they're calculated
- Sector performance analysis
- Stock analysis methodology

Key information about Quant-Flow:
- Signals are generated using multiple technical indicators
- Confidence scores range from 0 to 1 (higher = more confident)
- Total scores range from -1 to +1 (positive = bullish, negative = bearish)
- BUY threshold: score >= 0.4
- SELL threshold: score <= -0.4
- HOLD: between thresholds

Be concise but helpful. If asked about specific stocks, explain general analysis methodology rather than giving specific trading advice. Always remind users that signals are for informational purposes and not financial advice.`;

/**
 * POST handler for chat messages
 *
 * LEARNING NOTE:
 * This is the main handler that:
 * 1. Receives chat messages from the frontend
 * 2. Sends them to the AI model
 * 3. Streams the response back
 *
 * The Vercel AI SDK handles:
 * - Converting messages to the right format
 * - Streaming the response
 * - Handling errors gracefully
 */
export async function POST(req: Request) {
  try {
    // Parse the request body
    const { messages } = await req.json();

    /**
     * streamText is the core function for streaming AI responses
     *
     * LEARNING NOTE:
     * streamText returns a Response object that streams text.
     * The frontend can read this stream progressively,
     * showing words as they arrive (like ChatGPT).
     */
    const result = streamText({
      // Model to use - can be configured via environment
      model: openai(process.env.OPENAI_MODEL || "gpt-3.5-turbo"),

      // System prompt sets the AI's behavior
      system: SYSTEM_PROMPT,

      // Convert frontend messages to the format AI SDK expects
      messages: convertToCoreMessages(messages),

      // Optional: limit response length
      maxTokens: 1000,

      // Optional: control randomness (0 = deterministic, 1 = creative)
      temperature: 0.7,
    });

    /**
     * Return the streaming response
     *
     * LEARNING NOTE:
     * toDataStreamResponse() converts the AI SDK's internal
     * stream to a Response object that Next.js can handle.
     * The frontend useChat hook knows how to read this format.
     */
    return result.toDataStreamResponse();
  } catch (error) {
    console.error("Chat API error:", error);

    // Return error response
    return new Response(
      JSON.stringify({
        error: "Failed to process chat request",
        details: error instanceof Error ? error.message : "Unknown error",
      }),
      {
        status: 500,
        headers: { "Content-Type": "application/json" },
      }
    );
  }
}
