import { getSignals } from "@/lib/api";
import { SignalBadge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatCurrency, formatDate, formatPercent } from "@/lib/utils";

/**
 * Signals Page - Displays trading signals from the backend
 *
 * LEARNING MODULE 3:
 * -----------------
 * This is a React Server Component (RSC) that fetches data directly.
 *
 * Key concepts:
 * 1. **Async Component** - The function is async and awaits data
 * 2. **Server-side fetch** - Data is fetched on the server, not the browser
 * 3. **No useState/useEffect** - Server components can't use hooks
 * 4. **Automatic loading state** - loading.tsx shows while this loads
 * 5. **Automatic error handling** - error.tsx catches errors
 *
 * Benefits of Server Components:
 * - Faster initial page load (HTML sent with data)
 * - No client-side JavaScript for data fetching
 * - Direct database access possible (we use API though)
 * - Better SEO (search engines see content immediately)
 *
 * File path: frontend/app/signals/page.tsx
 * See: frontend/LEARNING.md#module-3-server-components
 */

// This tells Next.js to not cache this page (always fetch fresh data)
export const dynamic = "force-dynamic";

export default async function SignalsPage() {
  // Fetch signals from the backend API
  // This runs on the SERVER, not in the browser!
  const response = await getSignals({ limit: 50 });
  const signals = response.signals;

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Trading Signals</h1>
        <p className="text-gray-600 mt-2">
          Latest signals from the AdaptiveSignalEngine
        </p>
        <p className="text-sm text-gray-500 mt-1">
          Showing {signals.length} of {response.total} signals
        </p>
      </div>

      {/* Signals Grid */}
      {signals.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500">No signals found</p>
            <p className="text-sm text-gray-400 mt-2">
              Run the signal engine to generate signals
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {signals.map((signal) => (
            <Card key={signal.id} className="hover:shadow-md transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  {/* Ticker */}
                  <CardTitle className="text-xl">{signal.ticker}</CardTitle>
                  {/* Signal Type Badge */}
                  <SignalBadge type={signal.signal_type} />
                </div>
                <CardDescription>
                  {formatDate(signal.signal_date)}
                </CardDescription>
              </CardHeader>

              <CardContent>
                {/* Confidence Bar */}
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-600">Confidence</span>
                    <span className="font-medium">
                      {formatPercent(signal.confidence * 100)}
                    </span>
                  </div>
                  <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        signal.signal_type === "BUY"
                          ? "bg-buy"
                          : signal.signal_type === "SELL"
                            ? "bg-sell"
                            : "bg-hold"
                      }`}
                      style={{ width: `${signal.confidence * 100}%` }}
                    />
                  </div>
                </div>

                {/* Price Info */}
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Entry Price</span>
                    <span className="font-medium">
                      {formatCurrency(signal.entry_price)}
                    </span>
                  </div>

                  {signal.target_price && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Target</span>
                      <span className="text-buy-dark font-medium">
                        {formatCurrency(signal.target_price)}
                      </span>
                    </div>
                  )}

                  {signal.stop_loss && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Stop Loss</span>
                      <span className="text-sell-dark font-medium">
                        {formatCurrency(signal.stop_loss)}
                      </span>
                    </div>
                  )}

                  {signal.risk_reward_ratio && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Risk/Reward</span>
                      <span className="font-medium">
                        1:{signal.risk_reward_ratio.toFixed(2)}
                      </span>
                    </div>
                  )}
                </div>

                {/* Outcome (if closed) */}
                {signal.outcome_result && (
                  <div className="mt-4 pt-3 border-t">
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Outcome</span>
                      <span
                        className={`text-sm font-medium ${
                          signal.return_pct && signal.return_pct > 0
                            ? "text-buy-dark"
                            : "text-sell-dark"
                        }`}
                      >
                        {signal.outcome_result.replace("_", " ")}
                        {signal.return_pct !== null && (
                          <> ({formatPercent(signal.return_pct)})</>
                        )}
                      </span>
                    </div>
                  </div>
                )}

                {/* Warnings */}
                {signal.warnings && signal.warnings.length > 0 && (
                  <div className="mt-4 pt-3 border-t">
                    <div className="text-xs text-amber-600">
                      ⚠️ {signal.warnings[0]}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
