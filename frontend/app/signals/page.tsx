import { getSignals } from "@/lib/api";
import { SignalsList } from "@/components/signals/SignalsList";

/**
 * Signals Page - Displays trading signals from the backend
 *
 * LEARNING MODULE 3 & 4:
 * ---------------------
 * This demonstrates the HYBRID pattern: Server + Client Components together.
 *
 * How it works:
 * 1. This page is a SERVER Component (async, fetches data)
 * 2. It passes data to SignalsList, a CLIENT Component
 * 3. SignalsList handles filtering/searching client-side
 *
 * Benefits:
 * - Fast initial load (server-rendered HTML with data)
 * - Interactive filtering without page reloads
 * - No loading spinners for filter changes
 * - SEO friendly (data in initial HTML)
 *
 * File path: frontend/app/signals/page.tsx
 * See: frontend/LEARNING.md#module-4-hybrid-rendering
 */

// This tells Next.js to not cache this page (always fetch fresh data)
export const dynamic = "force-dynamic";

export default async function SignalsPage() {
  // Fetch signals from the backend API
  // This runs on the SERVER, not in the browser!
  // Fetch all signals (use high limit to get everything)
  const response = await getSignals({ limit: 500 });
  const signals = response.signals;

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Trading Signals</h1>
        <p className="text-gray-600 mt-2">
          Latest signals from the AdaptiveSignalEngine
        </p>
      </div>

      {/* Interactive Signals List (Client Component) */}
      <SignalsList signals={signals} total={response.total} />
    </div>
  );
}
