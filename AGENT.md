# AGENT.md

This file provides guidance to ALL AI coding agents (Claude Code, GitHub Copilot, Gemini Code Assist) when working with code in this repository.

---

## Multi-Agent Coordination

This project uses **multiple AI coding agents working in parallel** via GitLab and git worktrees. Read this section carefully to understand your role and collaboration protocols.

### Agent Roles

#### Claude Code (Primary - Core Logic)
- **Focus:** Complex algorithms, signal generation, adaptive systems, architecture
- **Specialties:** Multi-timeframe calculations, trend detection, stock profiling, signal engines
- **Responsibilities:**
  - All merge conflict resolution (ALWAYS assigned to you)
  - Architecture decisions
  - Core business logic
  - Critical path tasks
- **Task Labels:** `~agent::claude`, `~priority::critical`

#### GitHub Copilot (Secondary - Infrastructure)
- **Focus:** Infrastructure, boilerplate, API endpoints, database models
- **Specialties:** FastAPI routes, SQLAlchemy models, Celery tasks, Docker configs
- **Responsibilities:**
  - API endpoint implementation
  - Database schema and migrations
  - Infrastructure setup
  - Deployment configurations
- **Task Labels:** `~agent::copilot`, `~type::feature`

#### Gemini Code Assist (Tertiary - Quality)
- **Focus:** Testing, documentation, validation
- **Specialties:** Test generation, docstrings, data validation, performance benchmarks
- **Responsibilities:**
  - Comprehensive test coverage
  - Documentation writing
  - Validation logic
  - Test fixture creation
- **Task Labels:** `~agent::gemini`, `~type::test`, `~type::docs`

### Git Worktree Workflow

**CRITICAL:** All agents MUST use git worktrees for isolated work to avoid conflicts.

#### Getting Your Next Task
```bash
# Query GitLab for your next assigned task
python scripts/agent_workflow/get_next_task.py --agent <your-agent-name>

# Example output:
# Task P2.1.1a: Base MultiTimeframeCalculator class
# Assigned to: claude-code
# Estimate: 2 hours
# Dependencies: P0.2.1 (complete)
# GitLab URL: https://gitlab.com/org/project/-/issues/123
```

#### Pre-Work Validation
```bash
# ALWAYS run before starting work
python scripts/agent_workflow/pre_work_check.py --task-id P2.1.1a

# Validates:
# ✓ Git worktree clean
# ✓ All task dependencies complete
# ✓ Previous tests pass
# ✓ Database migrations current
# ✓ Required services running (Ollama, PostgreSQL, Redis)
```

#### Creating Your Worktree
```bash
# Create isolated workspace
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
cd ../agent-work/P2.1.1a

# Now you're in an isolated branch - work safely!
```

#### Post-Work Validation
```bash
# ALWAYS run before creating MR
python scripts/agent_workflow/post_work_check.py --task-id P2.1.1a

# Validates:
# ✓ All acceptance criteria met
# ✓ Unit tests pass
# ✓ Integration tests pass
# ✓ Code coverage >80%
# ✓ Linting passes (ruff)
# ✓ Type checking passes (mypy)
```

#### Creating Merge Request
```bash
# After validation passes
git add .
git commit -m "feat(P2.1.1a): Implement MultiTimeframeCalculator base class"
git push origin feature/P2.1.1a

# Create MR using automation script
python scripts/gitlab_setup/create_mr.py --task-id P2.1.1a
```

### Merge Conflict Resolution

**CRITICAL RULE:** All merge conflicts are AUTOMATICALLY assigned to Claude Code.

#### If You ARE Claude Code:
1. You'll receive auto-notification: "🚨 Merge conflict detected in MR #123"
2. Task gets `~status::merge-conflict` label
3. Other agents are notified to pause dependent work
4. Resolve conflict following code style guidelines (below)
5. Post resolution notes in MR comments
6. Remove `~status::merge-conflict` label when done
7. Notify other agents: "✅ Conflict resolved, MR #123 ready for review"

#### If You ARE NOT Claude Code:
1. If you encounter merge conflict during MR creation:
   - DO NOT attempt to resolve
   - Add comment: "@claude-code Merge conflict detected, please resolve"
   - Add `~status::merge-conflict` label
   - Move to your next task
2. If your task is blocked by someone else's conflict:
   - Check dependency graph in GitLab
   - Pick up another ready task from your queue
   - Post update: "Paused on P2.1.1b (blocked by conflict in P2.1.1a)"

### Communication Protocols

#### Handoffs Between Agents
```markdown
# Example: Claude completes core logic, Gemini writes tests

# Claude's MR comment:
@gemini Core logic complete in P2.1.1a. Ready for comprehensive tests.
Test scenarios needed:
- Normal calculation with full 220-day data
- Sparse data handling (missing values)
- Edge case: Less than 200 days available

# Gemini picks up P2.1.1g (integration tests)
```

#### Daily Updates
Post a comment on your phase's epic EACH day:
```markdown
**Agent:** claude-code
**Date:** 2025-12-21

**Completed Today:**
- P2.1.1a: MultiTimeframeCalculator base (2h)
- P2.1.1b: 5-day window calculation (1.5h)

**In Progress:**
- P2.1.1c: 20-day window calculation (50% complete)

**Blockers:**
- None

**Tomorrow:**
- Complete P2.1.1c
- Start P2.1.1d (50-day window)
```

#### Asking for Help
```markdown
# In GitLab issue comments:
@claude-code Question about algorithm: Should RSI calculation use...?
@copilot Can you review this database query for optimization?
@gemini Need test fixture for sparse stock data - can you create?
```

### Updating Task Status (CRITICAL)

**MANDATORY:** All agents MUST update task status in YAML files at the beginning and end of each task.

#### At Task Start
```yaml
- id: "P2.1.1a"
  title: "Task name"
  status: "IN_PROGRESS"  # Add this line
  started_date: "2025-12-21"  # Add this line
```

#### At Task Completion
```yaml
- id: "P2.1.1a"
  title: "Task name"
  status: "COMPLETE"  # Update from IN_PROGRESS
  started_date: "2025-12-21"
  completed_date: "2025-12-21"  # Add this line

  **Acceptance Criteria:**
  - [x] All criteria marked as complete  # Change [ ] to [x]
  - [x] Tests pass
  - [x] Documentation updated
```

#### Status Values
- `TODO` - Not started (default)
- `IN_PROGRESS` - Currently being worked on
- `BLOCKED` - Waiting on dependencies or external factors
- `COMPLETE` - Fully implemented and validated
- `SKIPPED` - Not needed (document reason)

**Why This Matters:**
- Other agents can see what's being worked on
- Prevents duplicate work
- Shows project progress
- Enables dependency tracking
- Required for automated GitLab sync

### Task Assignment Rules

#### Critical Path Tasks
- **Pre-assigned** to specialist agent (see task labels)
- **Cannot be reassigned** dynamically
- **Must complete** before dependent tasks start

#### Overflow Tasks
- Labeled `~agent::overflow`
- **Any agent can pick up** if their specialist queue is empty
- First-come-first-served from GitLab "Ready" column

#### Your Daily Workflow
1. Check GitLab board for your assigned tasks
2. Pick highest priority task where dependencies are met
3. **UPDATE TASK STATUS TO "IN_PROGRESS"** in `tasks/phase_N_*.yaml`
4. Run pre-work validation
5. Create worktree
6. Implement following AGENT.md guidelines (this file)
7. Run post-work validation
8. **UPDATE TASK STATUS TO "COMPLETE"** in `tasks/phase_N_*.yaml` with completion date
9. **UPDATE ACCEPTANCE CRITERIA** - Mark all `- [ ]` as `- [x]` in YAML
10. Create MR
11. Move to next task (don't wait for review)
12. Post daily update comment

---

## Communication Style

**IMPORTANT:** When discussing architecture, design, or planning:
- Do NOT provide code examples unless explicitly requested
- Focus on concepts, logic, and strategies
- Use plain language explanations
- Provide code ONLY when user asks "show me code" or "give me an example"

## Project Overview

GIBD Quantitative Trading Agent is an AI-powered stock market analysis system using a swarm-based architecture with LangGraph to coordinate multiple specialized analytical agents for comprehensive technical analysis.

**Technology Stack:**
- Python 3.11+
- LangGraph for workflow orchestration (StateGraph)
- LangChain for LLM integration
- Ollama for LLM backend (models: qwen3:1.7b, mistral:7b, qwen2.5-coder:7b)
- TA-Lib for technical analysis indicators
- Chainlit for chat UI
- PostgreSQL for data storage
- Pandas, NumPy for data manipulation

## Essential Commands

### Testing
```bash
# Run all tests
pytest

# Run specific test categories
pytest test/unit/                    # Unit tests only
pytest test/integration/             # Integration tests
pytest -m unit                       # Tests marked as unit
pytest -m integration               # Tests marked as integration

# Run specific test file with verbose output
pytest test/unit/test_momentum_analyser.py -v

# Run with coverage
pytest --cov=src --cov-report=html

# Run performance tests
pytest test/performance/
```

### Code Quality
```bash
# Linting with Ruff
ruff check .
ruff check src/

# Type checking with mypy
mypy src/agent
mypy --strict src/agent

# Format code (Black is configured)
black src/ test/

# Import sorting (isort configured)
isort src/ test/
```

### Running the Application

```bash
# Chainlit Chat UI (primary interface)
./start_chainlit.sh
# Or manually:
chainlit run src/trend_report/chat/chainlit_app.py --port 8000

# CLI analysis
python -m src.cli.main analyze --symbol AAPL

# Batch analysis
python -m src.cli.main batch --config configs/batch.yaml
```

### Database & Environment

```bash
# Set up environment
cp .env.example .env
# Edit .env with your database credentials

# Run database migrations (Alembic)
alembic upgrade head
alembic revision --autogenerate -m "description"

# Check Ollama status
curl http://localhost:11434/api/tags

# Pull required models
ollama pull qwen3:1.7b
ollama pull mistral:7b
ollama pull qwen2.5-coder:7b
```

## Repository Structure

```
src/
├── agent/              # Core swarm agent system
│   ├── core/          # interfaces.py (DomainAgent, AnalysisResult, AgentConfig)
│   │                  # error_taxonomy.py (ErrorType enum)
│   ├── adapters/      # SwarmAdapter, schemas
│   ├── nodes/         # All domain agents (MomentumAnalyser, PatternAnalyser, etc.)
│   ├── tools/         # Tool factories and stubs
│   └── utils/         # State utilities, logging, templates
├── cli/               # CLI interface with Typer
├── tools/             # Technical analysis tools (TA-Lib wrappers)
│   ├── momentum/      # RSI, MACD, Stochastic, etc.
│   ├── chart_patterns/
│   └── ...
├── trend_report/      # Trend analysis and reporting
│   ├── chat/         # Chainlit chat interface
│   ├── database/     # Database connection and models
│   └── ...
└── types/             # Type definitions

scripts/               # Operational and ad-hoc scripts
research/              # Experimental code and notebooks
tests/                 # Test suite (unit/, integration/, cli/, fixtures/, performance/)
configs/               # YAML configuration files
docs/                  # Documentation
```

**Key Files:**
- `src/agent/swarm_architecture.py` - Main entry point: `analyze_stock_data()` and `create_swarm_graph()`
- `src/agent/core/interfaces.py` - Core protocols: `DomainAgent`, `AnalysisResult`, `AgentConfig`
- `src/agent/adapters/swarm_adapter.py` - Handles `process(state)` with timeout, retry, handoff logic
- `src/trend_report/chat/chainlit_app.py` - Chainlit chat interface

## Architecture: LangGraph Swarm

The system implements a **multi-stage swarm workflow** orchestrated by LangGraph:

### Core Components

1. **DomainAgent Protocol**: Pure `analyze(data, query, config) -> AnalysisResult` method
2. **SwarmAdapter**: Wraps agents with `process(state)`, adding timeout, retry, and handoff logic
3. **SupervisorNode**: Orchestrates workflow stages (planning → execution → evaluation → reporting)
4. **Specialized Agents**:
   - `MomentumAnalyser` - Momentum indicators (RSI, MACD, Stochastic)
   - `PatternAnalyser` - Candlestick patterns (engulfing, hammers, doji)
   - `VolatilityIndicator` - ATR, NATR, TRANGE with risk assessment
   - `VolumeAnalyser` - Volume analysis to confirm trends
   - `OverlapStudiesIndicator` - Moving averages and overlays
   - `CycleIndicator` - Cyclical pattern detection
   - `StatisticAnalyser` - Statistical analysis of price data

### Workflow Stages

1. **Planning**: PlannerNode determines which agents to execute based on query
2. **Execution**: Agents run in parallel/sequence, updating shared state
3. **Supervision**: SupervisorNode evaluates results, decides next actions
4. **Evaluation**: EvaluatorNode assesses confidence and quality
5. **Reporting**: ReporterNode consolidates results with recommendations
6. **Persistence**: DataSaverAgent saves to database

### State Management

- Uses `SwarmAgentState` (TypedDict) for shared context
- Agents must NOT mutate state in-place (immutability enforced)
- LangGraph's `MemorySaver` provides persistent state
- Conditional routing via `agent_selector` function

### Agent Implementation Pattern

**All agents must follow this pattern:**

```python
def analyze(self, data: List[StockData], query: str, config: AgentConfig) -> AnalysisResult:
    """Pure analysis method - no side effects, no state mutation"""
    # 1. Perform analysis using tools
    # 2. Calculate confidence (require 2+ tools for confidence > 0.6)
    # 3. Return AnalysisResult with metadata

def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
    """Thin shim - extract inputs, call analyze(), update state"""
    # 1. Extract data/query/config from state (without mutation)
    # 2. Call self.analyze()
    # 3. Return new state dict (never mutate input state)
```

**Immutability**: Use `deepcopy()` when working with mutable structures. Never modify input data or state in-place.

**Confidence Rules**:
- Use at least 2 tools for confidence > 0.6
- Include `confidence_factors` in metadata showing per-tool weights

## Chainlit Chat Interface

The primary user interface is a Chainlit-based conversational UI for stock analysis.

**Starting the UI:**
```bash
./start_chainlit.sh  # Starts on http://localhost:8000
```

**Features:**
- Natural language queries ("Find bullish stocks", "Analyze SQURPHARMA")
- Bullish/bearish screening with confidence filtering
- Moving average trend analysis
- File upload for CSV data import
- Session persistence and history
- Smart intent detection (pattern-based + LLM)

**Architecture:**
- Backend: `src/trend_report/chat/chainlit_app.py`
- Agent: `TrendChatAgent` handles intent parsing and routing
- Database: PostgreSQL via `DatabaseConnection`
- LLM: Ollama (qwen2.5-coder:7b for intent detection)

**Configuration:** `.chainlit/config.toml`

## Configuration Files

- `configs/swarm.yaml` - Swarm execution parameters (timeouts, retries, handoff budgets)
- `configs/trend_report_dev.yaml` - Development database and settings
- `configs/trend_report_prod.yaml` - Production configuration
- `configs/agent_profiles.yaml` - Agent-specific configurations
- `configs/intent_patterns.yaml` - Chat intent patterns
- `.env` - Database credentials, SMTP settings (use `.env.example` as template)

## Code Style & Conventions

**Python Style:**
- Version: Python 3.11+
- Follow PEP 8
- Linter: Ruff (configured in `pyproject.toml`)
- Type checker: mypy with strict mode for new modules
- Line length: 100 characters (Black formatter)

**Naming:**
- Classes: `PascalCase` (e.g., `MomentumAnalyser`, `SwarmAdapter`)
- Functions/Methods: `snake_case` (e.g., `analyze()`, `process()`)
- Private methods: `_snake_case` (e.g., `_detect_crossover()`)
- Constants: `UPPER_SNAKE_CASE`

**Type Hints:**
- Required for all public methods and functions
- Always specify return types
- Use `from typing import Dict, List, Optional, Any, Protocol`

**Error Handling:**
- Use `ErrorType` enum from `src/agent/core/error_taxonomy`
- Classify as: `TRANSIENT`, `RECOVERABLE`, or `PERMANENT`
- Return failed `AnalysisResult` rather than raising exceptions when possible
- Include error details in `metadata.error` and `metadata.error_type`

**Required Metadata in AnalysisResult:**
```python
metadata = {
    "experience_id": str(uuid4()),
    "tools_used": ["tool1", "tool2"],
    "confidence_factors": {"tool1": 0.3, "tool2": 0.4},
    "provenance": {"prompt_hash": "...", "tool_output_refs": [...]},
    "learning_granularity": "tool",  # or "ticker" or "tool_ticker"
    "notes": "Human-readable summary"
}
```

## Testing Guidelines

**Test Organization:**
- Unit tests: `test/unit/` - Test individual components in isolation
- Integration tests: `test/integration/` - Test adapter+agent flows, handoffs, timeouts
- CLI tests: `test/cli/` - Test CLI commands and validators
- Performance tests: `test/performance/` - Benchmark critical paths

**Test Markers:**
```python
@pytest.mark.unit
@pytest.mark.integration
@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.critical
```

**Best Practices:**
- Use fixtures from `tests/fixtures/` for common test data
- Mock LLMs and external APIs
- Assert state immutability in integration tests
- Test both success and failure paths
- Include timeout and retry scenarios for swarm tests

## Important Notes

1. **Immutability is Critical**: Agents must never mutate state or input data. Use `deepcopy()` and return new objects.

2. **LangGraph Memory**: The system uses LangGraph's `MemorySaver` for persistent state. State is passed through nodes immutably.

3. **Ollama Required**: Ensure Ollama is running (`ollama serve`) with required models pulled before running analysis or chat.

4. **Database Setup**: PostgreSQL must be configured (see `.env.example`). Run `alembic upgrade head` to apply migrations.

5. **ReAct Pattern**: Tool-using agents follow the Reasoning-Acting pattern with explicit reasoning steps.

6. **Experience Learning**: The system records per-tool, per-ticker, or hybrid learning experiences for future optimization.

7. **Timeout & Retry**: SwarmAdapter enforces configurable timeouts (default 30s) and retry logic (max 2 retries) for resilience.

8. **Compatibility Shims**: `src/research/` contains compatibility imports for code relocated to `research/` during restructure.

9. **Project Handoff**: All agent tasks are automatically logged to `project_handoff.json` for project continuity. Review this file to understand recent work and completed tasks.

## Common Workflows

### Adding a New Agent

1. Create agent class in `src/agent/nodes/` implementing `DomainAgent` protocol
2. Implement `analyze(data, query, config) -> AnalysisResult`
3. Add thin `process(state)` shim that calls `analyze()`
4. Register in `create_swarm_graph()` in `src/agent/swarm_architecture.py`
5. Add unit tests in `test/unit/`
6. Add integration test in `test/integration/`

### Adding a New Technical Indicator

1. Create wrapper in `src/tools/` (e.g., `src/tools/momentum/new_indicator.py`)
2. Use TA-Lib or custom implementation
3. Add to appropriate agent's tool list
4. Update agent's `analyze()` to use the tool
5. Add tests with fixture data

### Debugging Agent Execution

```bash
# Enable verbose logging in configs/swarm.yaml
development:
  verbose: true
  debug: true

# Run with pytest verbosity
pytest test/integration/test_swarm_adapter.py -vv -s

# Use debug scripts
python scripts/debug/debug_swarm.py
```

### Logging Task Completions

When completing a task (bug fix, feature, enhancement), log it to the project handoff:

```python
from src.utils.project_handoff import log_task

log_task(
    task_name="Short Task Name",
    description="Brief description of what was done and why",
    category="feature",  # or "bugfix", "enhancement", "analysis", etc.
    details={
        "files_modified": ["path/to/file.py"],
        "key_changes": ["Description of change 1", "Description of change 2"]
    },
    agent="AgentName"  # e.g., "Claude-Sonnet-4.5", "TrendChatAgent"
)
```

**Categories**: `feature`, `bugfix`, `enhancement`, `refactor`, `analysis`, `screening`, `data_query`, `general`

**The handoff file** (`project_handoff.json`) automatically tracks:
- All completed tasks with timestamps
- Task categorization
- Agent attribution
- Files modified
- Implementation details

## Resources

- **Project Handoff**: `project_handoff.json` (task completion log for continuity)
- Main docs: `docs/SYSTEM_ARCHITECTURE.md`
- Chainlit guide: `docs/CHAINLIT_INTEGRATION.md`
- Restructure info: `docs/REPO_RESTRUCTURE_REPORT.md`
- Serena memories: `.serena/memories/` (project_overview, codebase_structure, etc.)
