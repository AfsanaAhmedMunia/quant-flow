/**
 * Signals List Component (Client Component)
 *
 * LEARNING MODULE 4:
 * -----------------
 * This is the main interactive component for the signals page.
 * It combines Server Component data with Client Component interactivity.
 *
 * Key concepts:
 * 1. **Hybrid rendering** - Server fetches data, client handles interaction
 * 2. **useState** - Manages filter state locally
 * 3. **useMemo** - Optimizes filtering by caching results
 * 4. **useDebounce** - Prevents excessive filtering while typing
 *
 * Data flow:
 * 1. Server Component fetches all signals
 * 2. Passes signals to this Client Component
 * 3. This component filters/searches client-side
 * 4. No additional API calls needed!
 *
 * File path: frontend/components/signals/SignalsList.tsx
 * See: frontend/LEARNING.md#module-4-interactive-lists
 */

"use client";

import { useState, useMemo } from "react";
import { Signal, SignalType } from "@/lib/types";
import { SignalCard } from "./SignalCard";
import { SignalFilter } from "./SignalFilter";
import { useDebounce } from "@/hooks/useDebounce";
import { Card, CardContent } from "@/components/ui/card";

interface SignalsListProps {
  /** All signals from the server */
  signals: Signal[];
  /** Total count from API */
  total: number;
}

export function SignalsList({ signals, total }: SignalsListProps) {
  // Filter state - these are "controlled" by React
  const [signalType, setSignalType] = useState<SignalType>("all");
  const [tickerSearch, setTickerSearch] = useState("");

  // Debounce the search to avoid filtering on every keystroke
  // This waits 300ms after user stops typing before filtering
  const debouncedSearch = useDebounce(tickerSearch, 300);

  /**
   * Filter signals based on current filter state
   *
   * LEARNING NOTE: useMemo
   * useMemo caches the result of this filtering operation.
   * It only re-runs when signalType or debouncedSearch changes.
   * This prevents unnecessary filtering on every render.
   */
  const filteredSignals = useMemo(() => {
    return signals.filter((signal) => {
      // Filter by signal type
      if (signalType !== "all" && signal.signal_type !== signalType) {
        return false;
      }

      // Filter by ticker search (case-insensitive)
      if (debouncedSearch) {
        const searchLower = debouncedSearch.toLowerCase();
        if (!signal.ticker.toLowerCase().includes(searchLower)) {
          return false;
        }
      }

      return true;
    });
  }, [signals, signalType, debouncedSearch]);

  return (
    <div>
      {/* Filter Controls */}
      <SignalFilter
        signalType={signalType}
        onSignalTypeChange={setSignalType}
        tickerSearch={tickerSearch}
        onTickerSearchChange={setTickerSearch}
      />

      {/* Results Count */}
      <p className="text-sm text-gray-500 mb-4">
        Showing {filteredSignals.length} of {total} signals
        {signalType !== "all" && ` (${signalType} only)`}
        {debouncedSearch && ` matching "${debouncedSearch}"`}
      </p>

      {/* Signals Grid */}
      {filteredSignals.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500">No signals match your filters</p>
            <p className="text-sm text-gray-400 mt-2">
              Try adjusting your search or filter settings
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredSignals.map((signal, index) => (
            <SignalCard
              key={signal.id ?? `${signal.ticker}-${signal.signal_date}-${index}`}
              signal={signal}
            />
          ))}
        </div>
      )}
    </div>
  );
}
