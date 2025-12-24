import Link from "next/link";

/**
 * Header Component - Main navigation bar
 *
 * LEARNING MODULE 2:
 * -----------------
 * This component demonstrates several Next.js and React concepts:
 *
 * 1. `Link` from 'next/link':
 *    - Used for client-side navigation
 *    - Prefetches pages in the background
 *    - No full page reload (SPA-like experience)
 *
 * 2. Layout component pattern:
 *    - Placed in layout.tsx to persist across pages
 *    - Only the page content changes, header stays
 *
 * 3. Responsive design with Tailwind:
 *    - `hidden md:flex` - hide on mobile, show on medium+
 *    - `gap-6` - consistent spacing between items
 *
 * File path: frontend/components/layout/Header.tsx
 * See: frontend/LEARNING.md#module-2-header-component
 */

export function Header() {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-gray-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/60">
      <div className="container mx-auto flex h-14 items-center px-4">
        {/* Logo / Brand */}
        <Link href="/" className="flex items-center gap-2">
          <span className="text-xl font-bold text-gray-900">
            Quant-Flow
          </span>
          <span className="rounded bg-gray-100 px-1.5 py-0.5 text-xs font-medium text-gray-600">
            DSE
          </span>
        </Link>

        {/* Navigation Links */}
        <nav className="ml-8 hidden md:flex items-center gap-6">
          <Link
            href="/signals"
            className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
          >
            Signals
          </Link>
          <Link
            href="/charts"
            className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
          >
            Charts
          </Link>
          <Link
            href="/dashboard"
            className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
          >
            Dashboard
          </Link>
          <Link
            href="/chat"
            className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
          >
            AI Chat
          </Link>
        </nav>

        {/* Right side - Status indicator */}
        <div className="ml-auto flex items-center gap-4">
          {/* API Status Indicator */}
          <div className="flex items-center gap-2 text-sm">
            <div className="h-2 w-2 rounded-full bg-green-500" />
            <span className="hidden sm:inline text-gray-600">API Connected</span>
          </div>
        </div>
      </div>
    </header>
  );
}
