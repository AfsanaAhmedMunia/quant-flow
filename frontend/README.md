# Quant-Flow Frontend

A Next.js frontend for the Quant-Flow trading signal analysis system, featuring AI-powered Generative UI with Vercel AI SDK and LangChain.

## Quick Start

```bash
# Install dependencies
npm install

# Start development server (runs on port 3001)
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

## Prerequisites

1. **Node.js 18+** - Required for Next.js 14
2. **FastAPI Backend** - Running on port 5000
3. **Ollama** (for AI features) - Running on port 11434

```bash
# Install Ollama (macOS)
brew install ollama

# Pull a model
ollama pull llama3.1

# Start Ollama server
ollama serve
```

## Project Structure

```
frontend/
├── app/                    # Next.js App Router pages
│   ├── layout.tsx          # Root layout (wraps all pages)
│   ├── page.tsx            # Home page (/)
│   ├── signals/            # /signals route
│   ├── dashboard/          # /dashboard route
│   ├── chat/               # /chat route
│   └── api/                # API routes
├── components/             # React components
├── lib/                    # Utility functions and API client
├── hooks/                  # Custom React hooks
├── LEARNING.md             # Learning guide for each module
└── README.md               # This file
```

## Learning Path

This frontend is designed as an incremental learning experience. See [LEARNING.md](./LEARNING.md) for detailed explanations of each module:

1. **Module 1**: Next.js Setup & Basics
2. **Module 2**: React Components & Tailwind
3. **Module 3**: Data Fetching from FastAPI
4. **Module 4**: Interactive Client Components
5. **Module 5**: Charts & Visualization
6. **Module 6**: LangChain + Ollama
7. **Module 7**: Vercel AI SDK Streaming
8. **Module 8**: Generative UI
9. **Module 9**: Advanced LangChain Agents
10. **Module 10**: Production Polish

## Environment Variables

Copy `.env.example` to `.env.local` and configure:

```bash
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:5000

# Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

## Development

The frontend proxies `/backend/*` requests to `http://localhost:5000/api/v1/*` to avoid CORS issues during development.

## Tech Stack

- **Next.js 14** - React framework with App Router
- **TypeScript** - Type safety
- **Tailwind CSS** - Utility-first styling
- **Vercel AI SDK** - Streaming chat and generative UI
- **LangChain.js** - LLM orchestration
- **Ollama** - Local LLM inference
