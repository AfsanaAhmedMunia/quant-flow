/**
 * Home Page - The main landing page of Quant-Flow
 *
 * LEARNING MODULE 1:
 * -----------------
 * In Next.js App Router, page.tsx files define the actual page content.
 * The file path determines the URL route:
 *   - app/page.tsx         -> / (home)
 *   - app/signals/page.tsx -> /signals
 *   - app/chat/page.tsx    -> /chat
 *
 * Key concepts:
 * 1. This is a React Server Component (RSC) by default
 * 2. RSCs run on the server and send HTML to the client
 * 3. No JavaScript is sent to the browser for this component
 *
 * File path: frontend/app/page.tsx
 * See: frontend/LEARNING.md#module-1-pages
 */

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8">
      {/* Hero Section */}
      <div className="text-center max-w-3xl">
        {/* Logo/Title */}
        <h1 className="text-5xl font-bold text-gray-900 mb-4">
          Quant-Flow
        </h1>

        {/* Subtitle */}
        <p className="text-xl text-gray-600 mb-8">
          Quantitative Trading Signal Analysis for Dhaka Stock Exchange
        </p>

        {/* Signal Type Badges - Preview of what we'll build */}
        <div className="flex justify-center gap-4 mb-12">
          <span className="px-4 py-2 rounded-full bg-buy-light text-buy-dark font-semibold">
            BUY Signals
          </span>
          <span className="px-4 py-2 rounded-full bg-hold-light text-hold-dark font-semibold">
            HOLD Signals
          </span>
          <span className="px-4 py-2 rounded-full bg-sell-light text-sell-dark font-semibold">
            SELL Signals
          </span>
        </div>

        {/* Navigation Cards - Will become real links in Module 2 */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Signals Card */}
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-200 hover:shadow-md transition-shadow">
            <h2 className="text-lg font-semibold text-gray-900 mb-2">
              📊 Signals
            </h2>
            <p className="text-gray-600 text-sm">
              View latest trading signals from the analysis engine
            </p>
          </div>

          {/* Dashboard Card */}
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-200 hover:shadow-md transition-shadow">
            <h2 className="text-lg font-semibold text-gray-900 mb-2">
              📈 Dashboard
            </h2>
            <p className="text-gray-600 text-sm">
              Charts, metrics, and sector performance overview
            </p>
          </div>

          {/* Chat Card */}
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-200 hover:shadow-md transition-shadow">
            <h2 className="text-lg font-semibold text-gray-900 mb-2">
              💬 AI Chat
            </h2>
            <p className="text-gray-600 text-sm">
              Ask questions about stocks and get AI-powered insights
            </p>
          </div>
        </div>

        {/* Tech Stack Info */}
        <p className="mt-12 text-sm text-gray-500">
          Built with Next.js 14 • Vercel AI SDK • LangChain • Ollama
        </p>
      </div>
    </main>
  );
}
