import Link from "next/link";

/**
 * Footer Component - Page footer with links and info
 *
 * LEARNING MODULE 2:
 * -----------------
 * The footer shows at the bottom of every page.
 * Like the Header, it's placed in layout.tsx.
 *
 * Design patterns:
 * - Grid layout for responsive columns
 * - External links open in new tab (`target="_blank"`)
 * - `rel="noopener noreferrer"` for security with external links
 *
 * File path: frontend/components/layout/Footer.tsx
 * See: frontend/LEARNING.md#module-2-footer-component
 */

export function Footer() {
  return (
    <footer className="border-t border-gray-200 bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Column */}
          <div className="col-span-1 md:col-span-2">
            <h3 className="text-lg font-bold text-gray-900">Quant-Flow</h3>
            <p className="mt-2 text-sm text-gray-600">
              Quantitative trading signal analysis for Dhaka Stock Exchange.
              Built with Next.js, Vercel AI SDK, and LangChain.
            </p>
          </div>

          {/* Navigation Column */}
          <div>
            <h4 className="font-semibold text-gray-900">Navigation</h4>
            <ul className="mt-2 space-y-2 text-sm">
              <li>
                <Link href="/signals" className="text-gray-600 hover:text-gray-900">
                  Signals
                </Link>
              </li>
              <li>
                <Link href="/dashboard" className="text-gray-600 hover:text-gray-900">
                  Dashboard
                </Link>
              </li>
              <li>
                <Link href="/chat" className="text-gray-600 hover:text-gray-900">
                  AI Chat
                </Link>
              </li>
            </ul>
          </div>

          {/* Resources Column */}
          <div>
            <h4 className="font-semibold text-gray-900">Resources</h4>
            <ul className="mt-2 space-y-2 text-sm">
              <li>
                <a
                  href="https://nextjs.org/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900"
                >
                  Next.js Docs
                </a>
              </li>
              <li>
                <a
                  href="https://ai-sdk.dev/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900"
                >
                  Vercel AI SDK
                </a>
              </li>
              <li>
                <a
                  href="https://js.langchain.com/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900"
                >
                  LangChain.js
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="mt-8 border-t border-gray-200 pt-4 text-center text-sm text-gray-500">
          <p>
            © {new Date().getFullYear()} Quant-Flow. Learning project for AI-powered trading interfaces.
          </p>
        </div>
      </div>
    </footer>
  );
}
