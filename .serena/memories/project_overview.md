# Quant-Flow Project Overview

- Purpose: AI-powered quantitative trading system for Dhaka Stock Exchange (DSE), delivering deterministic fast-track analysis (95% <500ms) and LLM-enhanced smart-track (5%) for complex patterns, generating swing-trading signals end-to-end (entry/exit) via multi-agent LangGraph architecture.
- Core features: multi-timeframe analysis, adaptive thresholds, exit system (7 conditions incl. chandelier stops), sector/index filters, backtesting, PostgreSQL storage, Chainlit chat UI, FastAPI REST, Celery scheduling, caching (Redis+memory), Ollama-backed LLM tools.
- Multi-agent roles (per AGENT.md): Claude Code = core logic/merge conflicts; GitHub Copilot = infra/APIs/DB/migrations/CLI; Gemini = tests/docs/validation. Critical conflicts resolved by Claude only.
- Entry points: Chainlit chat (`src/trend_report/chat/chainlit_app.py`), FastAPI (`src/api/main.py` future phases), CLI (`quant-flow` script via `src/cli/main.py`).
- Task management: tasks/*.yaml with phase/epic stories; must update status/acceptance checkboxes, started/completed dates; use git worktrees per task.
- Key dependencies: Python 3.11+, LangGraph/ LangChain, TA-Lib, pandas/numpy, FastAPI, SQLAlchemy/Alembic, psycopg2, Celery+Redis, Chainlit, pydantic, typer/rich, python-dotenv.
- Important infra: PostgreSQL, Redis, Ollama models (qwen3:1.7b, mistral:7b, qwen2.5-coder:7b).
