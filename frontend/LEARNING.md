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

- [Module 1: Hello Next.js](#module-1-hello-nextjs---project-setup) ✅ Current
- [Module 2: Components 101](#module-2-components-101---react--tailwind) 🔜
- [Module 3: Data Fetching](#module-3-data-fetching---server-components) 🔜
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

*Coming in the next update...*

---

# Module 3: Data Fetching - Server Components

*Coming in the next update...*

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
