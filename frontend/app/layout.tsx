import type { Metadata } from "next";
import "./globals.css";
import { Header } from "@/components/layout/Header";
import { Footer } from "@/components/layout/Footer";

/**
 * Root Layout - Wraps all pages in the application
 *
 * LEARNING MODULE 1 & 2:
 * ----------------------
 * In Next.js App Router, layout.tsx defines a wrapper that persists across
 * page navigations. Think of it as a template that surrounds your page content.
 *
 * Key concepts:
 * 1. `children` - This is the page content that will be rendered inside the layout
 * 2. `Metadata` - SEO information like title and description
 * 3. This layout applies to ALL routes in the app/ directory
 *
 * MODULE 2 UPDATE:
 * We've added Header and Footer components that will appear on every page.
 * The `flex flex-col min-h-screen` pattern ensures the footer stays at bottom.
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
      <body className="flex min-h-screen flex-col bg-gray-50 antialiased">
        {/* Header - persists across all pages */}
        <Header />

        {/* Main content - grows to fill available space */}
        <main className="flex-1">{children}</main>

        {/* Footer - stays at bottom */}
        <Footer />
      </body>
    </html>
  );
}
