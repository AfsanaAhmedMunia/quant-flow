/**
 * Signal Filter Component
 *
 * LEARNING MODULE 4:
 * -----------------
 * This is a Client Component that provides interactive filtering.
 *
 * Key concepts:
 * 1. **"use client"** - Required for components using hooks/interactivity
 * 2. **useState** - Manages local component state
 * 3. **Controlled inputs** - React controls the input value
 * 4. **Callback props** - Parent passes handlers to children
 *
 * Client vs Server Components:
 * - Server Components: Fetch data, can't use hooks
 * - Client Components: Interactive, use hooks like useState
 *
 * File path: frontend/components/signals/SignalFilter.tsx
 * See: frontend/LEARNING.md#module-4-client-components
 */

"use client";

import { SignalType } from "@/lib/types";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

interface SignalFilterProps {
  /** Current signal type filter */
  signalType: SignalType;
  /** Callback when signal type changes */
  onSignalTypeChange: (type: SignalType) => void;
  /** Current ticker search value */
  tickerSearch: string;
  /** Callback when ticker search changes */
  onTickerSearchChange: (search: string) => void;
}

/**
 * Filter controls for the signals list
 *
 * LEARNING NOTE:
 * This component demonstrates the "lifting state up" pattern.
 * The parent component owns the state, this component just displays
 * controls and calls callbacks when user interacts.
 */
export function SignalFilter({
  signalType,
  onSignalTypeChange,
  tickerSearch,
  onTickerSearchChange,
}: SignalFilterProps) {
  // Signal type options
  const signalTypes: { value: SignalType; label: string }[] = [
    { value: "all", label: "All" },
    { value: "BUY", label: "BUY" },
    { value: "HOLD", label: "HOLD" },
    { value: "SELL", label: "SELL" },
  ];

  return (
    <div className="flex flex-col sm:flex-row gap-4 mb-6">
      {/* Ticker Search with Clear Button */}
      <div className="flex-1 relative">
        <Input
          type="text"
          placeholder="Search by ticker (e.g., GP, BATBC)"
          value={tickerSearch}
          onChange={(e) => onTickerSearchChange(e.target.value)}
          className="w-full pr-10"
        />
        {/* Clear button - only show when there's text */}
        {tickerSearch && (
          <button
            type="button"
            onClick={() => onTickerSearchChange("")}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 focus:outline-none"
            aria-label="Clear search"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-5 w-5"
              viewBox="0 0 20 20"
              fill="currentColor"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        )}
      </div>

      {/* Signal Type Filter Buttons */}
      <div className="flex gap-2">
        {signalTypes.map((type) => (
          <Button
            key={type.value}
            variant={signalType === type.value ? "default" : "outline"}
            size="sm"
            onClick={() => onSignalTypeChange(type.value)}
            className={
              signalType === type.value
                ? type.value === "BUY"
                  ? "bg-buy hover:bg-buy-dark"
                  : type.value === "SELL"
                    ? "bg-sell hover:bg-sell-dark"
                    : type.value === "HOLD"
                      ? "bg-hold hover:bg-hold-dark"
                      : ""
                : ""
            }
          >
            {type.label}
          </Button>
        ))}
      </div>
    </div>
  );
}
