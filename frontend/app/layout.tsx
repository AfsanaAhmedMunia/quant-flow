import type { Metadata } from "next";
import "./globals.css";

/**
 * Root Layout - Wraps all pages in the application
 *
 * LEARNING MODULE 1:
 * -----------------
 * In Next.js App Router, layout.tsx defines a wrapper that persists across
 * page navigations. Think of it as a template that surrounds your page content.
 *
 * Key concepts:
 * 1. `children` - This is the page content that will be rendered inside the layout
 * 2. `Metadata` - SEO information like title and description
 * 3. This layout applies to ALL routes in the app/ directory
 *
 * File path: frontend/app/layout.tsx
 * See: frontend/LEARNING.md#module-1-layouts
 */

export const metadata: Metadata = {
  title: "Quant-Flow | DSE Trading Signals",
  description:
    "Quantitative trading signal analysis for Dhaka Stock Exchange (DSE)",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50 antialiased">{children}</body>
    </html>
  );
}
