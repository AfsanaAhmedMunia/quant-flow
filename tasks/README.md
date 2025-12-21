# GIBD Quant Agent - Task Breakdown for Multi-Agent Implementation

**Project Type:** Greenfield initialization
**Total Effort:** 569 hours across 6 phases
**Duration:** 14.5 weeks
**Agents:** Claude Code, GitHub Copilot, Gemini Code Assist

---

## Overview

This directory contains granular task definitions for implementing the GIBD Quantitative Trading Agent system. Tasks are designed for parallel execution by multiple AI coding agents using GitLab for coordination and git worktrees for isolation.

---

## Directory Structure

```
tasks/
├── README.md (this file)
├── phase_0_initialization.yaml (Week 0 setup - 16h)
├── phase_1_foundation.yaml (Phase 1 - 92h, ~40 tasks)
├── phase_2_fast_track.yaml (Phase 2 - 136h, ~50 tasks)
├── phase_3_signals.yaml (Phase 3 - 122h, ~45 tasks)
├── phase_4_backtesting.yaml (Phase 4 - 75h, ~30 tasks)
├── phase_5_optimization.yaml (Phase 5 - 70h, ~25 tasks)
├── phase_6_production.yaml (Phase 6 - 74h, ~30 tasks)
├── dependency_graph.yaml (Task dependencies)
├── agent_assignments.yaml (Agent specializations)
└── .templates/
    ├── task_template.md (GitLab issue template)
    ├── merge_request_template.md (MR template)
    └── test_templates/ (Test file templates)
```

---

## Task Structure

Each task YAML file follows this schema:

```yaml
phase:
  id: "PHASE-2"
  name: "Enhanced Fast Track Engine"
  duration_weeks: 3.5
  total_hours: 136
  prerequisites: ["PHASE-1"]

  epics:
    - id: "EPIC-2.1"
      title: "Core Indicator Pipeline"

      stories:
        - id: "STORY-2.1.1"
          title: "Multi-Timeframe Calculator"

          tasks:
            - id: "P2.1.1a"
              title: "Base calculator class"
              estimate_hours: 2
              assigned_agent: "claude-code"
              critical_path: true
              blocks: ["P2.1.1b"]
              # ... full task definition
```

---

## Agent Roles

### Claude Code (Primary - Core Logic)
- Complex algorithms (signal generation, adaptive thresholds)
- Core calculators (multi-timeframe, trend detection)
- Architecture decisions
- **Merge conflict resolution (always)**

### GitHub Copilot (Secondary - Infrastructure)
- API endpoints (FastAPI routes)
- Database models (SQLAlchemy, Alembic migrations)
- Celery task definitions
- Docker/deployment configuration

### Gemini Code Assist (Tertiary - Quality)
- Test generation (unit, integration, performance)
- Documentation (docstrings, API docs)
- Data validation logic
- Performance benchmarking scripts

### Dynamic Assignment
- Agents can pick tasks from "Ready" column in GitLab board
- If specialist is busy, others can take with `~agent::overflow` label
- Critical path tasks are pre-assigned (no dynamic pick)

---

## Workflow

### 1. Task Assignment
```bash
# Agent checks GitLab board for next task
python scripts/gitlab_setup/get_next_task.py --agent claude-code

# Returns task P2.1.1a with full context
```

### 2. Pre-Work Validation
```bash
# Automated validation before starting work
python scripts/agent_workflow/pre_work_check.py --task-id P2.1.1a

# Checks:
# ✓ Git worktree clean
# ✓ All dependencies complete
# ✓ Previous tests pass
# ✓ Database migrations current
# ✓ Ollama models available
```

### 3. Create Worktree
```bash
# Isolated work environment
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
cd ../agent-work/P2.1.1a

# Agent works in isolation
```

### 4. Implementation
```bash
# Agent implements task following AGENT.md guidelines
# Uses test templates from test/templates/
# Follows code style from pyproject.toml
```

### 5. Post-Work Validation
```bash
# Automated validation after completion
python scripts/agent_workflow/post_work_check.py --task-id P2.1.1a

# Checks:
# ✓ All acceptance criteria met
# ✓ Unit tests pass
# ✓ Integration tests pass
# ✓ Code coverage >80%
# ✓ Linting passes (ruff)
# ✓ Type checking passes (mypy)
```

### 6. Create Merge Request
```bash
# MR with automated checks
python scripts/gitlab_setup/create_mr.py --task-id P2.1.1a

# GitLab CI/CD runs:
# - Full test suite
# - Dependency validation
# - Conflict detection
```

### 7. Conflict Resolution (if needed)
```bash
# If merge conflict detected:
# 1. GitLab auto-assigns to @claude-code-agent
# 2. Adds ~status::merge-conflict label
# 3. Notifies other agents to pause dependent tasks
# 4. Claude Code resolves within flexible timeline
```

### 8. Merge & Update
```bash
# After approval, merge and update tracking
git checkout master
git merge feature/P2.1.1a
python scripts/agent_workflow/update_handoff.py --task-id P2.1.1a --status complete
```

---

## Dependency Management

### Critical Paths (Serialized)

These tasks MUST complete before others can start:

**Phase 1 → Phase 2 Blocker:**
- P1.3.2f (Database schema complete) blocks ALL Phase 2 tasks

**Phase 2 Critical Chain:**
```
P2.1.1a (Base calculator)
  → P2.1.1b,c,d,e (Timeframe calculations)
    → P2.1.1f (Alignment checker)
      → P2.2.1a (Indicator pipeline integration)
```

**Phase 3 Critical Chain:**
```
P3.1.1a (Stock calibrator base)
  → P3.1.2a (Batch calibration)
    → P3.3.1a (Signal engine with adaptive thresholds)
```

### Parallel Execution

These can run simultaneously:
- P2.1.2* (Trend detector tasks) || P2.1.3* (Tool selector tasks)
- P3.2.1* (Sector manager) || P3.4.1* (Swing trading enhancements)
- P4.1.1* (Backtesting) || P4.2.1* (Celery tasks)

---

## Phase Gates (Automated Validation)

### Gate: Phase 1 → Phase 2
```yaml
required_checks:
  - all_tasks_closed: "SELECT COUNT(*) FROM issues WHERE epic='PHASE-1' AND status!='closed'"
  - database_schema: "alembic current == head"
  - security_fixes: "bandit -r src/ -lll" # No high/critical issues
  - tests_pass: "pytest test/integration/ --maxfail=0"
  - performance: "pytest test/performance/test_data_quality.py" # <2s for 1000 records

automated: true
manual_approval: false
```

### Gate: Phase 2 → Phase 3
```yaml
required_checks:
  - indicator_pipeline_performance: "<500ms for single stock (p95)"
  - batch_performance: "<60s for 300 stocks"
  - cache_hit_rate: ">85%"
  - trend_detectors_tested: "coverage report | grep trend_detector | awk '{print $4}' >= 90%"

automated: true
manual_approval: true  # Architecture review by human
approval_required_from: ["@tech-lead"]
```

---

## GitLab Setup

### 1. Initialize Project
```bash
# Run this once to set up GitLab structure
python scripts/gitlab_setup/init_project.py \
  --project-url https://gitlab.com/your-org/gibd-quant-agent \
  --token $GITLAB_TOKEN

# Creates:
# - 6 epics (one per phase)
# - ~220 issues (all tasks)
# - Labels (~phase::1-6, ~agent::*, ~priority::*, ~type::*)
# - Milestones (Week 0, Phase 1-6)
# - Boards (per phase + integration board)
```

### 2. Boards
- **Phase 2 Board:** Columns: Backlog → Ready → In Progress → Review → Done
- **Integration Board:** Cross-phase dependencies
- **Blocker Board:** Merge conflicts, failed tests, blocked tasks

### 3. Labels
- `~phase::0` through `~phase::6`
- `~agent::claude`, `~agent::copilot`, `~agent::gemini`, `~agent::overflow`
- `~priority::critical`, `~priority::high`, `~priority::medium`, `~priority::low`
- `~type::feature`, `~type::bugfix`, `~type::test`, `~type::docs`
- `~status::blocked`, `~status::merge-conflict`, `~status::review-needed`
- `~swing-trading`, `~external-review`, `~security`, `~performance`

---

## Test Templates

Located in `test/templates/`, templates for common test patterns:

### Calculator Test Template
```python
# test/templates/test_calculator_template.py
# Copy to test/unit/test_your_calculator.py
```

### API Endpoint Test Template
```python
# test/templates/test_api_endpoint_template.py
# Copy to test/integration/test_your_endpoint.py
```

### Celery Task Test Template
```python
# test/templates/test_celery_task_template.py
# Copy to test/unit/test_your_task.py
```

---

## Monitoring Progress

### Daily Status
```bash
# Check overall progress
python scripts/gitlab_setup/status_report.py

# Output:
# Phase 1: 38/40 tasks complete (95%)
# Phase 2: 12/50 tasks complete (24%)
# Blocked: 3 tasks (merge conflicts)
# ETA: Week 8 of 14.5
```

### Burn-down Chart
```bash
# Generate burn-down chart
python scripts/gitlab_setup/burndown.py --output reports/burndown.png
```

### Agent Metrics
```bash
# Per-agent statistics
python scripts/gitlab_setup/agent_stats.py

# Output:
# Claude Code: 45 tasks, 92h, 98% test pass rate
# Copilot: 32 tasks, 68h, 94% test pass rate
# Gemini: 28 tasks, 54h, 100% test pass rate
```

---

## Rollback Procedure

If a task introduces critical bugs:

```bash
# 1. Revert merge
git revert -m 1 <merge-commit-hash>

# 2. Reopen task in GitLab
python scripts/gitlab_setup/reopen_task.py --task-id P2.1.1a

# 3. Re-assign with ~priority::critical
# 4. Agent fixes and resubmits
```

---

## Common Issues

### Issue: Merge Conflict
**Resolution:**
1. GitLab auto-assigns to @claude-code-agent
2. Claude Code pulls both branches
3. Resolves conflict following AGENT.md guidelines
4. Posts resolution notes in MR
5. Other agents notified when resolved

### Issue: Test Failure After Merge
**Resolution:**
1. CI/CD flags failure
2. Adds `~status::test-failure` label
3. Re-assigns to original task agent
4. Agent investigates using test output
5. Hotfix created with `~priority::critical`

### Issue: Dependency Cycle Detected
**Resolution:**
1. Dependency validator catches during MR
2. Blocks merge automatically
3. Task reassigned for refactoring
4. Circular dependency broken

---

## Getting Started

### For Greenfield Initialization (Week 0)

```bash
# 1. Clone repository
git clone <repo-url>
cd gibd-quant-agent

# 2. Run initialization tasks (see phase_0_initialization.yaml)
python scripts/init_project.py

# 3. Set up GitLab
python scripts/gitlab_setup/init_project.py --token $GITLAB_TOKEN

# 4. Agents start with Phase 0 tasks
# First task: P0.1 - Project structure setup
```

### For Agents

```bash
# 1. Read AGENT.md thoroughly
cat AGENT.md

# 2. Get next assigned task
python scripts/gitlab_setup/get_next_task.py --agent <your-name>

# 3. Follow workflow (sections 1-8 above)
```

---

## Success Metrics

### Task Completion
- Target: 100% tasks completed within 14.5 weeks
- Tracked: GitLab milestone completion %

### Quality
- Unit test coverage: >80% (enforced)
- Integration test pass rate: >95%
- Zero high/critical security issues (Bandit)
- Zero type errors (mypy --strict on new code)

### Performance
- Single stock analysis: <500ms (p95)
- Batch 300 stocks: <60s
- Cache hit rate: >85%
- API response time: <200ms (p95)

### Collaboration
- Merge conflict resolution time: <4 hours (median)
- Test failure fix time: <2 hours (median)
- Code review turnaround: <24 hours

---

## Next Steps

1. Read phase_0_initialization.yaml
2. Run initialization scripts
3. Set up local development environment
4. Agents begin with first assigned tasks
5. Daily standup via GitLab comments

**Ready to build!**
