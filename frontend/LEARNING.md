# Quant-Flow Frontend Learning Guide

This guide teaches you Next.js, React, Vercel AI SDK, and LangChain by building a real trading signal analysis interface. Each module builds on the previous one, with concepts explained as you encounter them in code.

---

## How to Use This Guide

1. **Read the concept** - Understand what you're learning
2. **Review the code** - Look at the annotated source files
3. **Try the exercise** - Practice what you learned
4. **Take the quiz** - Test your understanding

---

## Table of Contents

- [Module 1: Hello Next.js](#module-1-hello-nextjs---project-setup) ✅
- [Module 2: Components 101](#module-2-components-101---react--tailwind) ✅
- [Module 3: Data Fetching](#module-3-data-fetching---server-components) ✅ Current
- [Module 4: Interactive Components](#module-4-interactive-components---client-state) 🔜
- [Module 5: Charts & Visualization](#module-5-charts--visualization) 🔜
- [Module 6: LangChain Basics](#module-6-langchain-basics---llm-connection) 🔜
- [Module 7: Vercel AI SDK](#module-7-vercel-ai-sdk---streaming-chat) 🔜
- [Module 8: Generative UI](#module-8-generative-ui---ai-rendered-components) 🔜
- [Module 9: Advanced LangChain](#module-9-advanced-langchain---agents) 🔜
- [Module 10: Production Polish](#module-10-production-polish) 🔜

---

# Module 1: Hello Next.js - Project Setup

## What You'll Learn

- What Next.js is and why we use it
- The App Router architecture
- How `layout.tsx` and `page.tsx` work together
- Running your first Next.js app

## Why It Matters

Next.js is the most popular React framework for building production web applications. It provides:
- **File-based routing** - Create pages by adding files
- **Server-side rendering** - Better SEO and performance
- **API routes** - Backend endpoints in the same project
- **Zero configuration** - Works out of the box

For Quant-Flow, Next.js gives us a modern foundation for building the AI chat interface with streaming support.

---

## Concept: What is Next.js?

**Next.js** is a React framework that adds structure and features on top of React:

```
React alone:          Next.js adds:
-----------          -------------
Components           + File-based routing
JSX                  + Server components
Hooks                + API routes
                     + Image optimization
                     + Built-in CSS support
```

### App Router vs Pages Router

Next.js 13+ introduced the **App Router** (what we use):

```
OLD (Pages Router):     NEW (App Router):
pages/                  app/
├── index.tsx           ├── page.tsx        (home)
├── about.tsx           ├── about/
└── signals/            │   └── page.tsx    (about page)
    └── index.tsx       └── signals/
                            └── page.tsx    (signals page)
```

The App Router uses **React Server Components** by default, meaning components run on the server and send HTML to the client.

---

## Code Walkthrough

### File: `app/layout.tsx`

This is the **root layout** that wraps all pages:

```tsx
// Metadata for SEO - shows in browser tab and search results
export const metadata: Metadata = {
  title: "Quant-Flow | DSE Trading Signals",
  description: "Quantitative trading signal analysis...",
};

// The layout component
export default function RootLayout({
  children,  // <-- This is the page content
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>  {/* Page content goes here */}
    </html>
  );
}
```

**Key Points:**
- `children` is automatically passed by Next.js
- The layout persists across page navigation (good for headers/sidebars)
- `Metadata` export handles SEO automatically

### File: `app/page.tsx`

This is the **home page** (the `/` route):

```tsx
export default function HomePage() {
  return (
    <main>
      <h1>Quant-Flow</h1>
      {/* Rest of the page content */}
    </main>
  );
}
```

**Key Points:**
- File path `app/page.tsx` = URL path `/`
- This is a **Server Component** - runs on the server
- No `"use client"` directive means server-rendered

### File: `next.config.js`

Configuration file for Next.js:

```js
const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        destination: "http://localhost:5000/api/v1/:path*",
      },
    ];
  },
};
```

**Key Points:**
- `rewrites()` proxies requests to avoid CORS issues
- `/backend/signals` → `http://localhost:5000/api/v1/signals`

---

## Project Structure Explained

```
frontend/
├── app/                    # Next.js App Router
│   ├── layout.tsx          # Root layout (HTML wrapper)
│   ├── page.tsx            # Home page (/)
│   └── globals.css         # Global styles
├── package.json            # Dependencies and scripts
├── next.config.js          # Next.js configuration
├── tsconfig.json           # TypeScript configuration
├── tailwind.config.js      # Tailwind CSS configuration
└── postcss.config.js       # PostCSS (required for Tailwind)
```

---

## Running the App

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Open [http://localhost:3001](http://localhost:3001) to see your app!

---

## Key Takeaways

1. **Next.js = React + Routing + Server Features**
2. **`app/` directory** uses the new App Router
3. **`layout.tsx`** wraps pages (persists across navigation)
4. **`page.tsx`** defines the actual page content
5. **File path = URL path** (e.g., `app/signals/page.tsx` = `/signals`)

---

## Exercise

Create a new page at `/about`:

1. Create the directory: `app/about/`
2. Create the file: `app/about/page.tsx`
3. Add a simple component that returns some JSX
4. Navigate to `http://localhost:3001/about`

<details>
<summary>Solution</summary>

```tsx
// app/about/page.tsx
export default function AboutPage() {
  return (
    <main className="p-8">
      <h1 className="text-3xl font-bold">About Quant-Flow</h1>
      <p className="mt-4">
        A quantitative trading signal system for DSE.
      </p>
    </main>
  );
}
```

</details>

---

## Quiz

1. **What is the purpose of `layout.tsx`?**
   - A) Define page content
   - B) Wrap pages with shared UI that persists across navigation
   - C) Configure build settings
   - D) Handle API requests

2. **What URL does `app/signals/page.tsx` correspond to?**
   - A) `/app/signals`
   - B) `/signals/page`
   - C) `/signals`
   - D) `/page/signals`

3. **Are components in the App Router server or client rendered by default?**
   - A) Client-rendered
   - B) Server-rendered
   - C) Both equally
   - D) Neither

<details>
<summary>Answers</summary>

1. **B** - Layouts wrap pages and persist across navigation
2. **C** - The file path `app/signals/page.tsx` maps to `/signals`
3. **B** - App Router components are Server Components by default

</details>

---

## What's Next?

In **Module 2**, you'll learn:
- How to create reusable React components
- Tailwind CSS utility classes
- Setting up shadcn/ui component library
- Building a Header and Footer

---

# Module 2: Components 101 - React + Tailwind

## What You'll Learn

- Creating reusable React components
- TypeScript interfaces for component props
- Tailwind CSS utility classes
- The `cn()` utility for class merging
- Compound component pattern

## Why It Matters

Components are the building blocks of React applications. Well-designed components:
- **Reduce code duplication** - Write once, use everywhere
- **Improve consistency** - Same styling across the app
- **Make testing easier** - Isolated, predictable behavior
- **Enable composition** - Build complex UIs from simple parts

---

## Concept: What is a React Component?

A React component is a **JavaScript function that returns JSX** (HTML-like syntax):

```tsx
// Simple component
function Greeting() {
  return <h1>Hello, World!</h1>;
}

// Component with props (parameters)
function Greeting({ name }: { name: string }) {
  return <h1>Hello, {name}!</h1>;
}

// Usage
<Greeting name="Quant-Flow" />
```

### Props (Properties)

Props are how you pass data to components:

```tsx
interface ButtonProps {
  variant: "primary" | "secondary";
  size: "sm" | "md" | "lg";
  children: React.ReactNode;  // The content inside the button
}

function Button({ variant, size, children }: ButtonProps) {
  return <button className={`btn-${variant} btn-${size}`}>{children}</button>;
}
```

---

## Concept: Tailwind CSS

Tailwind is a **utility-first** CSS framework. Instead of writing CSS classes:

```css
/* Traditional CSS */
.card {
  padding: 1rem;
  background: white;
  border-radius: 0.5rem;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
```

You use utility classes directly in HTML:

```tsx
{/* Tailwind */}
<div className="p-4 bg-white rounded-lg shadow-sm">
  Card content
</div>
```

### Common Tailwind Classes

| Class | CSS Equivalent |
|-------|----------------|
| `p-4` | `padding: 1rem` |
| `m-2` | `margin: 0.5rem` |
| `bg-white` | `background: white` |
| `text-gray-600` | `color: #4b5563` |
| `rounded-lg` | `border-radius: 0.5rem` |
| `shadow-sm` | `box-shadow: 0 1px 2px...` |
| `flex` | `display: flex` |
| `items-center` | `align-items: center` |
| `gap-4` | `gap: 1rem` |

---

## Code Walkthrough

### File: `lib/utils.ts` - The cn() Helper

```tsx
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

**Why we need this:**
- `clsx`: Conditionally join class names
- `twMerge`: Resolve Tailwind class conflicts

```tsx
// Example: Later classes override earlier ones
cn("px-2 py-1", "px-4")  // Result: "py-1 px-4" (px-4 wins)

// Conditional classes
cn("base-class", isActive && "bg-blue-500")
```

### File: `components/ui/button.tsx`

```tsx
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "outline" | "buy" | "sell";
  size?: "sm" | "md" | "lg";
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "md", ...props }, ref) => {
    return (
      <button
        className={cn(
          // Base styles (always applied)
          "inline-flex items-center justify-center rounded-md font-medium",

          // Variant styles (one of these)
          { default: "bg-gray-900 text-white", /*...*/ }[variant],

          // Size styles (one of these)
          { sm: "h-8 px-3 text-sm", /*...*/ }[size],

          // Custom className from props (allows overrides)
          className
        )}
        ref={ref}
        {...props}  // Spread remaining props (onClick, disabled, etc.)
      />
    );
  }
);
```

**Key Patterns:**
1. **`React.forwardRef`** - Allows refs to be passed through
2. **`extends React.ButtonHTMLAttributes`** - Inherits all native button props
3. **`...props`** - Passes through onClick, disabled, type, etc.
4. **`cn()`** - Merges all class strings with conflict resolution

### File: `components/ui/card.tsx` - Compound Components

```tsx
// Multiple related components exported together
const Card = ({ className, ...props }) => (
  <div className={cn("rounded-xl border bg-white shadow-sm", className)} {...props} />
);

const CardHeader = ({ className, ...props }) => (
  <div className={cn("flex flex-col space-y-1.5 p-6", className)} {...props} />
);

const CardTitle = ({ className, ...props }) => (
  <h3 className={cn("text-xl font-semibold", className)} {...props} />
);

// Usage - components work together
<Card>
  <CardHeader>
    <CardTitle>GP Stock</CardTitle>
  </CardHeader>
  <CardContent>Price: 450 BDT</CardContent>
</Card>
```

### File: `components/ui/badge.tsx` - SignalBadge

```tsx
function SignalBadge({ type }: { type: "BUY" | "SELL" | "HOLD" }) {
  const variant = type.toLowerCase() as "buy" | "sell" | "hold";
  return <Badge variant={variant}>{type}</Badge>;
}

// Usage - automatically styled based on signal type
<SignalBadge type="BUY" />   // Green
<SignalBadge type="SELL" />  // Red
<SignalBadge type="HOLD" />  // Amber
```

### File: `components/layout/Header.tsx`

```tsx
import Link from "next/link";

export function Header() {
  return (
    <header className="sticky top-0 z-50 border-b bg-white/95 backdrop-blur">
      {/* Logo */}
      <Link href="/">Quant-Flow</Link>

      {/* Navigation */}
      <nav className="hidden md:flex gap-6">
        <Link href="/signals">Signals</Link>
        <Link href="/dashboard">Dashboard</Link>
        <Link href="/chat">AI Chat</Link>
      </nav>
    </header>
  );
}
```

**Key Concepts:**
- `Link` from `next/link` - Client-side navigation (no page reload)
- `hidden md:flex` - Hide on mobile, show on medium screens+
- `sticky top-0` - Stick to top when scrolling
- `backdrop-blur` - Frosted glass effect

---

## Files Created in Module 2

| File | Purpose |
|------|---------|
| `lib/utils.ts` | `cn()` helper and formatters |
| `components/ui/button.tsx` | Reusable button with variants |
| `components/ui/card.tsx` | Card compound components |
| `components/ui/badge.tsx` | Badge and SignalBadge |
| `components/ui/input.tsx` | Text input field |
| `components/layout/Header.tsx` | Navigation header |
| `components/layout/Footer.tsx` | Page footer |

---

## Key Takeaways

1. **Components are functions** that return JSX
2. **Props** pass data into components (like function parameters)
3. **Tailwind** uses utility classes instead of custom CSS
4. **`cn()`** merges class names and resolves conflicts
5. **Compound components** (Card, CardHeader, etc.) work together
6. **`forwardRef`** allows passing refs through components
7. **`...props` spread** passes through native HTML attributes

---

## Exercise

Create a `<ConfidenceBar>` component that shows a colored progress bar:

```tsx
// Usage
<ConfidenceBar value={0.75} />  // 75% filled, green
<ConfidenceBar value={0.3} />   // 30% filled, red
```

Requirements:
1. Accept a `value` prop (0 to 1)
2. Show percentage as width
3. Color: green if > 0.5, red if <= 0.5

<details>
<summary>Solution</summary>

```tsx
// components/ui/confidence-bar.tsx
interface ConfidenceBarProps {
  value: number;  // 0 to 1
  className?: string;
}

export function ConfidenceBar({ value, className }: ConfidenceBarProps) {
  const percentage = Math.round(value * 100);
  const isHigh = value > 0.5;

  return (
    <div className={cn("h-2 w-full bg-gray-200 rounded-full overflow-hidden", className)}>
      <div
        className={cn(
          "h-full rounded-full transition-all",
          isHigh ? "bg-buy" : "bg-sell"
        )}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}
```

</details>

---

## Quiz

1. **What does `...props` do in a component?**
   - A) Creates a new object
   - B) Spreads remaining props to the underlying element
   - C) Copies the component
   - D) Validates props

2. **What is the purpose of `cn()` utility?**
   - A) Create new components
   - B) Merge class names and resolve Tailwind conflicts
   - C) Navigate between pages
   - D) Fetch data from API

3. **What does `hidden md:flex` mean in Tailwind?**
   - A) Always hidden
   - B) Always flex
   - C) Hidden on mobile, flex on medium screens and up
   - D) Flex on mobile, hidden on medium screens

4. **Why use `React.forwardRef`?**
   - A) To forward props
   - B) To allow refs to be passed through the component
   - C) To forward state
   - D) To forward events

<details>
<summary>Answers</summary>

1. **B** - Spreads remaining props to the underlying element
2. **B** - Merge class names and resolve Tailwind conflicts
3. **C** - Hidden on mobile, flex on medium screens and up
4. **B** - To allow refs to be passed through the component

</details>

---

## What's Next?

In **Module 3**, you'll learn:
- React Server Components vs Client Components
- Fetching data from the FastAPI backend
- TypeScript interfaces matching Python models
- Loading states and error handling

---

# Module 3: Data Fetching - Server Components

## What You'll Learn

- React Server Components vs Client Components
- Fetching data in async Server Components
- TypeScript interfaces matching Python models
- Special files: `loading.tsx` and `error.tsx`
- API client pattern with error handling

## Why It Matters

Server Components let you fetch data directly on the server:
- **No loading spinners needed** - Data arrives with the HTML
- **No client-side JavaScript** - Smaller bundle size
- **Better SEO** - Search engines see actual content
- **Direct data access** - Can query databases directly

---

## Concept: Server vs Client Components

| Feature | Server Component | Client Component |
|---------|-----------------|------------------|
| Runs on | Server only | Browser |
| Can use | async/await, direct DB | useState, useEffect |
| Bundle size | Zero JS | Adds to bundle |
| Interactivity | None | Full |
| Default in App Router | ✅ Yes | Need "use client" |

**Rule of thumb:**
- Start with Server Components (default)
- Add `"use client"` only when you need hooks or event handlers

---

## Concept: Async Server Components

In Next.js App Router, page components can be async:

```tsx
// This is a Server Component (no "use client")
export default async function SignalsPage() {
  // This fetch runs on the SERVER, not in browser!
  const response = await fetch('http://backend/api/signals');
  const signals = await response.json();

  return (
    <div>
      {signals.map(signal => (
        <SignalCard key={signal.id} signal={signal} />
      ))}
    </div>
  );
}
```

**Key insight:** The `await` happens on the server. The browser receives ready-to-display HTML.

---

## Code Walkthrough

### File: `lib/types.ts` - TypeScript Interfaces

These match your Python models from `src/database/models.py`:

```tsx
// Matches SignalHistory model
export interface Signal {
  id: number;
  ticker: string;
  signal_date: string;        // ISO string
  signal_type: "BUY" | "SELL" | "HOLD";
  confidence: number;         // 0.0 to 1.0
  entry_price: number;
  target_price: number | null;
  stop_loss: number | null;
  // ... more fields
}

// Matches API response shape
export interface SignalsResponse {
  signals: Signal[];
  total: number;
  page: number;
  limit: number;
}
```

**Benefits:**
- IDE autocomplete for all fields
- Type errors caught at build time
- Documentation of data shapes

### File: `lib/api.ts` - API Client

```tsx
const API_BASE = "/backend";  // Proxied to localhost:5000

async function fetchAPI<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`);

  if (!response.ok) {
    throw new Error(`API Error: ${response.status}`);
  }

  return response.json();
}

export async function getSignals(params = {}): Promise<SignalsResponse> {
  const queryString = buildQueryString(params);
  return fetchAPI<SignalsResponse>(`/signals${queryString}`);
}
```

**Key patterns:**
- Generic `<T>` for type-safe responses
- Error handling with descriptive messages
- Query string builder for filters

### File: `app/signals/loading.tsx` - Loading State

```tsx
// This file is SPECIAL in App Router
// Next.js shows this automatically while page.tsx loads

export default function SignalsLoading() {
  return (
    <div className="animate-pulse">
      {/* Skeleton UI */}
      <div className="h-8 w-48 bg-gray-200 rounded" />
    </div>
  );
}
```

**No useState needed!** Next.js handles the loading state automatically.

### File: `app/signals/error.tsx` - Error Boundary

```tsx
"use client";  // Error boundaries must be Client Components

export default function SignalsError({
  error,
  reset,  // Function to retry
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <div>
      <h1>Error: {error.message}</h1>
      <button onClick={reset}>Try Again</button>
    </div>
  );
}
```

**Key points:**
- Must be a Client Component (`"use client"`)
- `reset` function provided by Next.js to retry
- Catches errors from the page and children

### File: `app/signals/page.tsx` - The Page

```tsx
import { getSignals } from "@/lib/api";

// Force dynamic rendering (always fetch fresh)
export const dynamic = "force-dynamic";

export default async function SignalsPage() {
  // SERVER-SIDE FETCH - runs before sending HTML
  const response = await getSignals({ limit: 50 });

  return (
    <div>
      {response.signals.map(signal => (
        <SignalCard key={signal.id} signal={signal} />
      ))}
    </div>
  );
}
```

**Flow:**
1. User navigates to `/signals`
2. Next.js shows `loading.tsx`
3. Server calls `getSignals()` via FastAPI
4. Server renders HTML with data
5. User sees complete page instantly

---

## Files Created in Module 3

| File | Purpose |
|------|---------|
| `lib/types.ts` | TypeScript interfaces for API data |
| `lib/api.ts` | API client with typed methods |
| `app/signals/page.tsx` | Server Component with data fetching |
| `app/signals/loading.tsx` | Automatic loading skeleton |
| `app/signals/error.tsx` | Error boundary with retry |

---

## Key Takeaways

1. **Server Components can be async** - Use `await` directly
2. **Data fetches on the server** - No useEffect needed
3. **`loading.tsx`** - Automatic loading state, no useState
4. **`error.tsx`** - Automatic error boundary, must be "use client"
5. **TypeScript interfaces** - Match your Python models
6. **API proxy** - `/backend/*` avoids CORS issues

---

## Exercise

Create a `/signals/[ticker]` dynamic route that shows signals for a specific stock.

1. Create `app/signals/[ticker]/page.tsx`
2. Use `params.ticker` to get the ticker from the URL
3. Call `getSignalsByTicker(params.ticker)`
4. Display the signals

<details>
<summary>Solution</summary>

```tsx
// app/signals/[ticker]/page.tsx
import { getSignalsByTicker } from "@/lib/api";
import { SignalBadge } from "@/components/ui/badge";

interface PageProps {
  params: { ticker: string };
}

export default async function TickerSignalsPage({ params }: PageProps) {
  const signals = await getSignalsByTicker(params.ticker);

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-3xl font-bold mb-8">
        Signals for {params.ticker}
      </h1>

      {signals.length === 0 ? (
        <p>No signals found for {params.ticker}</p>
      ) : (
        <div className="space-y-4">
          {signals.map(signal => (
            <div key={signal.id} className="p-4 border rounded">
              <SignalBadge type={signal.signal_type} />
              <p>Date: {signal.signal_date}</p>
              <p>Confidence: {signal.confidence}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
```

</details>

---

## Quiz

1. **What directive makes a component render in the browser?**
   - A) "use server"
   - B) "use client"
   - C) "use browser"
   - D) No directive needed

2. **Where does data fetching happen in an async Server Component?**
   - A) In the browser
   - B) On the server
   - C) Both
   - D) Neither

3. **What file shows automatically while a page is loading?**
   - A) loading.tsx
   - B) waiting.tsx
   - C) spinner.tsx
   - D) suspense.tsx

4. **Why must error.tsx be a Client Component?**
   - A) It uses fetch
   - B) It uses useState for error state
   - C) React error boundaries require client-side JavaScript
   - D) It's faster

<details>
<summary>Answers</summary>

1. **B** - "use client" makes it a Client Component
2. **B** - On the server, before HTML is sent
3. **A** - loading.tsx is the special file name
4. **C** - Error boundaries are a React feature that needs JS

</details>

---

## What's Next?

In **Module 4**, you'll learn:
- Adding interactivity with Client Components
- useState and useEffect hooks
- Event handlers (onClick, onChange)
- Building filter and search functionality

---

# Module 4: Interactive Components - Client State

*Coming in the next update...*

---

# Module 5: Charts & Visualization

*Coming in the next update...*

---

# Module 6: LangChain Basics - LLM Connection

*Coming in the next update...*

---

# Module 7: Vercel AI SDK - Streaming Chat

*Coming in the next update...*

---

# Module 8: Generative UI - AI-Rendered Components

*Coming in the next update...*

---

# Module 9: Advanced LangChain - Agents

*Coming in the next update...*

---

# Module 10: Production Polish

*Coming in the next update...*

---

## Glossary

| Term | Definition |
|------|------------|
| **App Router** | Next.js routing system using the `app/` directory |
| **RSC** | React Server Component - runs on the server |
| **Client Component** | React component that runs in the browser |
| **Layout** | Wrapper component that persists across pages |
| **Metadata** | SEO information (title, description) |
| **Rewrite** | URL proxy that hides the destination |

---

## Resources

- [Next.js Documentation](https://nextjs.org/docs)
- [React Documentation](https://react.dev)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [Vercel AI SDK](https://ai-sdk.dev/docs)
- [LangChain.js](https://js.langchain.com/docs)
