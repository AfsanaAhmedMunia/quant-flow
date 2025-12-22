# Quant-Flow

**Intelligent trading signals through orchestrated analysis**

Quant-Flow is a modern quantitative trading system for the Dhaka Stock Exchange (DSE), featuring a dual-mode architecture with deterministic fast-track analysis and LLM-enhanced intelligence for complex market scenarios.

---

## 🎯 Project Vision

Transform DSE stock analysis from reactive manual screening to **proactive, systematic signal generation** with:
- 95% deterministic fast-track analysis (<500ms per stock)
- 5% LLM-enhanced analysis for complex patterns
- Complete swing trading system (entry + exit signals)
- Multi-agent architecture built on LangGraph

---

## 📊 Key Features

### Dual-Mode Architecture
- **Fast Track (95%):** Deterministic indicator pipeline with adaptive thresholds
- **Smart Track (5%):** LLM-enhanced pattern recognition for edge cases

### Comprehensive Swing Trading
- Multi-timeframe analysis (5D, 20D, 50D, 200D, Weekly)
- Stock-specific adaptive thresholds
- Hold period recommendations (3-15 days)
- 7 exit conditions including Chandelier trailing stops
- Sector correlation and index trend filtering

### Production-Grade Infrastructure
- FastAPI REST API with JWT authentication
- Celery task queue for scheduled analysis
- PostgreSQL with optimized time-series storage
- Multi-layer caching (Redis + in-memory)
- Docker deployment with Prometheus monitoring

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Quant-Flow System                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌─────────────┐  │
│  │  Fast Track  │───▶│    Signal    │───▶│   Exit      │  │
│  │   Pipeline   │    │    Engine    │    │   System    │  │
│  └──────────────┘    └──────────────┘    └─────────────┘  │
│         │                    │                    │         │
│         ▼                    ▼                    ▼         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           PostgreSQL (Indicators + Signals)          │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌─────────────┐  │
│  │ Backtesting  │    │    Celery    │    │   FastAPI   │  │
│  │  Framework   │    │  Task Queue  │    │     API     │  │
│  └──────────────┘    └──────────────┘    └─────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Technology Stack:**
- Python 3.11+, LangGraph, LangChain
- TA-Lib for technical indicators
- PostgreSQL, Redis, Celery
- FastAPI, Chainlit (chat UI)
- Ollama LLMs (qwen3:1.7b, mistral:7b, qwen2.5-coder:7b)

---

## 📁 Project Structure

```
quant-flow/
├── tasks/                      # Multi-agent task definitions
│   ├── README.md              # Workflow guide
│   ├── phase_0_initialization.yaml
│   ├── dependency_graph.yaml
│   ├── agent_assignments.yaml
│   └── TASK_GENERATION_STATUS.md
│
├── docs/                       # Planning and design docs
│   ├── IMPROVEMENT_PLAN_V2*.md
│   ├── EXTERNAL_REVIEW_INTEGRATION.md
│   └── SWING_TRADING_ENHANCEMENTS.md
│
├── AGENT.md                    # Multi-agent coordination guide
└── README.md                   # This file
```

**Coming Soon (Phase 0 Implementation):**
```
quant-flow/
├── src/quantflow/             # Main application code
│   ├── fast_track/           # Deterministic pipeline
│   ├── signals/              # Signal generation
│   ├── backtesting/          # Outcome tracking
│   ├── api/                  # FastAPI endpoints
│   └── tasks/                # Celery tasks
│
├── tests/                     # Test suite
│   ├── unit/
│   ├── integration/
│   └── performance/
│
├── scripts/                   # Automation scripts
│   ├── gitlab_setup/
│   └── agent_workflow/
│
├── configs/                   # Configuration files
├── alembic/                   # Database migrations
├── .gitlab/                   # GitLab templates
└── pyproject.toml            # Dependencies & tooling
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- Ollama (for LLM backend)

### Installation

#### 1. Clone the repository
```bash
git clone https://github.com/your-org/quant-flow.git
cd quant-flow
```

#### 2. Create virtual environment
```bash
python3.11 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

#### 3. Install dependencies
```bash
# Production dependencies only
pip install -r requirements.txt

# Or with development tools
pip install -r dev-requirements.txt

# Or install as editable package
pip install -e .[dev]
```

#### 4. Configure environment
```bash
cp .env.example .env
# Edit .env with your GIBD database credentials
```

**Database Configuration:**

Quant-Flow uses the GIBD (Guardian Investment BD) PostgreSQL database as its data source. You'll need access to the GIBD database with the following credentials:

```bash
# In .env file
DATABASE_URL=postgresql://ws_gibd:your_password@10.0.0.80:5432/ws_gibd_dse_daily_trades
```

The system reads from:
- **ws_dse_daily_prices** - OHLCV stock price data (GIBD managed, read-only)
- **indicators** - Computed technical indicators in JSONB format (GIBD managed, read-only)

And creates the following Quant-Flow tables:
- **stock_profiles** - Stock-specific calibrated parameters
- **signal_history** - Trading signal history with outcomes
- **market_regimes** - Market regime classifications

#### 5. Run database migrations
```bash
# This creates Quant-Flow tables in the GIBD database
alembic upgrade head
```

#### 6. Start Ollama (for LLM features)
```bash
ollama serve
ollama pull qwen3:1.7b
ollama pull mistral:7b
ollama pull qwen2.5-coder:7b
```

#### 7. Start the application
```bash
# Chainlit chat UI
chainlit run src/trend_report/chat/chainlit_app.py --port 8000

# Or FastAPI server
uvicorn src.api.main:app --reload

# Or CLI
quant-flow --help
```

### Phase 0: Project Initialization

This project uses a **multi-agent implementation strategy** with Claude Code, GitHub Copilot, and Gemini Code Assist working in parallel.

**For Agents:**
1. Read [AGENT.md](AGENT.md) thoroughly
2. Review [tasks/README.md](tasks/README.md) for workflow
3. Start with Phase 0 tasks in [tasks/phase_0_initialization.yaml](tasks/phase_0_initialization.yaml)

**For Humans:**
1. Review planning docs in [docs/](docs/)
2. See [tasks/TASK_GENERATION_STATUS.md](tasks/TASK_GENERATION_STATUS.md) for current progress
3. GitLab setup coming in Phase 0

---

## 📈 Implementation Roadmap

| Phase | Duration | Effort | Key Deliverables |
|-------|----------|--------|------------------|
| **0. Initialization** | 0.5 weeks | 16h | Repository, tooling, AGENT.md |
| **1. Foundation** | 2 weeks | 92h | Security, database, data quality |
| **2. Fast Track Engine** | 3.5 weeks | 136h | Multi-timeframe, trends, pipeline |
| **3. Signal Generation** | 3 weeks | 122h | Adaptive thresholds, swing features |
| **4. Backtesting** | 2 weeks | 75h | Signal validation, exit system |
| **5. Optimization** | 2 weeks | 70h | Incremental calc, regime detection |
| **6. Production** | 2 weeks | 74h | Docker, monitoring, risk mgmt |
| **TOTAL** | **14.5 weeks** | **585h** | **Complete swing trading system** |

**With 3 agents working in parallel:** 10-12 weeks estimated

---

## 🎯 Success Metrics

### Performance Targets
- ✅ Single stock analysis: <500ms (p95)
- ✅ Batch 300 stocks: <60 seconds
- ✅ Cache hit rate: >85%
- ✅ API response time: <200ms (p95)

### Quality Targets
- ✅ Backtest win rate: >60%
- ✅ High-confidence signals: >70% win rate
- ✅ Sharpe ratio: >1.5
- ✅ Test coverage: >80%

### Business Impact
- 📊 Analyze 300+ DSE stocks daily (automated)
- 🎯 Generate entry + exit signals with full explainability
- 📈 Systematic swing trading (3-15 day holds)
- ⚡ Real-time analysis via Chainlit chat interface

---

## 🤝 Multi-Agent Development

This project is designed for **parallel implementation by multiple AI coding agents**:

- **Claude Code:** Core algorithms, signal logic, architecture
- **GitHub Copilot:** Infrastructure, APIs, database models
- **Gemini Code Assist:** Testing, documentation, validation

**Key Coordination Features:**
- Git worktree isolation (no conflicts)
- Automated merge conflict assignment to Claude Code
- Pre/post-work validation scripts
- GitLab integration for task tracking
- Phase gates with automated validation

See [AGENT.md](AGENT.md) for detailed workflow.

---

## 📚 Documentation

### Planning Documents (in `docs/`)
- **IMPROVEMENT_PLAN_V2.md** - Complete 6-phase implementation plan
- **SWING_TRADING_ENHANCEMENTS.md** - Swing trading requirements
- **EXTERNAL_REVIEW_INTEGRATION.md** - Design review analysis

### Task Management (in `tasks/`)
- **README.md** - Workflow guide for agents
- **phase_0_initialization.yaml** - Bootstrap tasks
- **dependency_graph.yaml** - Critical paths and gates
- **agent_assignments.yaml** - Specialist roles

### Agent Guide
- **AGENT.md** - Multi-agent coordination protocols

---

## 🔒 Security & Compliance

- ✅ SQL injection prevention (parameterized queries)
- ✅ XSS prevention (input sanitization)
- ✅ Secrets management (.env, never committed)
- ✅ JWT authentication for API
- ✅ No hardcoded credentials
- ✅ Bandit security scanning in CI/CD

---

## 📊 Swing Trading Features

### Entry Signals
- Multi-timeframe trend alignment
- Stochastic/MACD crossover detection
- Consolidation breakout identification
- Stock-specific RSI thresholds (calibrated)
- Sector correlation confirmation
- Index trend filter (DSEX)

### Exit Signals (7 Conditions)
1. RSI reversal (momentum peaked)
2. Partial profit (80% of target)
3. Time stop (max hold period exceeded)
4. Stop-loss hit (2 ATR)
5. Sector rotation (sector turned bearish)
6. Index breakdown (DSEX support broken)
7. Flat price exit (<1% range for 3 days)
8. **Chandelier trailing stop** (adaptive profit locking)

### Risk Management
- ATR-based position sizing
- Kelly Criterion optimization
- 2% max risk per trade
- Support/resistance targeting
- Earnings calendar avoidance

---

## 🛠️ Development Status

**Current Phase:** Phase 0 (Initialization)

**Completed:**
- ✅ Project naming and structure design
- ✅ Multi-agent task breakdown (220 tasks)
- ✅ Dependency graph and phase gates
- ✅ Agent coordination protocols
- ✅ Repository initialization

**Next Steps:**
1. Run Phase 0 tasks (16 hours, ~2 days with 3 agents)
2. Set up GitLab project and automation
3. Begin Phase 1 (Security + Database foundation)

See [tasks/TASK_GENERATION_STATUS.md](tasks/TASK_GENERATION_STATUS.md) for detailed progress.

---

## 📞 Contributing

This project uses a structured multi-agent workflow. Before contributing:

1. Read [AGENT.md](AGENT.md) - Understand agent roles and protocols
2. Review [tasks/README.md](tasks/README.md) - Workflow guide
3. Check GitLab board for assigned tasks
4. Use git worktrees for isolated work
5. Follow pre/post-work validation scripts

---

## 📄 License

**Proprietary - Guardian Investments Bangladesh**

This is proprietary software developed for Guardian Investments Bangladesh. All rights reserved.

---

## 🙏 Acknowledgments

- Multi-agent architecture inspired by [Anthropic's Long-Running Agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- Swing trading methodology adapted for DSE market structure
- Technical analysis powered by TA-Lib

---

**Quant-Flow** - From data to decisions, automatically.

Built with ❤️ by the Guardian Investments Bangladesh team and AI coding agents.
