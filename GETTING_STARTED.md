# Getting Started with Quant-Flow

**Welcome to Quant-Flow!** This guide will help you get started with the project, whether you're an AI agent or a human developer.

---

## 📍 You Are Here

```
Quant-Flow Project
├─ ✅ Repository created: /Users/mashfiqurrahman/Workspace/wizardsofts/quant-flow
├─ ✅ Initial commit: Multi-agent task system and planning docs
└─ 🎯 Next: Phase 0 Implementation (16 hours, ~2 days with 3 agents)
```

---

## 🤖 For AI Coding Agents

### Step 1: Read the Agent Guide
```bash
cd /Users/mashfiqurrahman/Workspace/wizardsofts/quant-flow
cat AGENT.md
```

**Key sections to understand:**
- Multi-Agent Coordination (your role: Claude/Copilot/Gemini)
- Git Worktree Workflow
- Merge Conflict Resolution
- Communication Protocols

### Step 2: Review Your Tasks
```bash
# Check Phase 0 tasks
cat tasks/phase_0_initialization.yaml

# See which tasks are assigned to you
grep "assigned_agent: <your-agent-name>" tasks/phase_0_initialization.yaml
```

**Claude Code** starts with:
- P0.1.1: Initialize Git repository (already done ✅)
- P0.2.1: Create pyproject.toml
- P0.3.1: Update AGENT.md (already done ✅)

**GitHub Copilot** starts with:
- P0.1.2: Create directory structure
- P0.1.4: Configure GitLab CI/CD skeleton
- P0.2.2: Create requirements files

**Gemini Code Assist** starts with:
- P0.2.3: Create .env.example
- P0.2.4: Set up pytest configuration
- P0.3.2: Create GitLab templates

### Step 3: Set Up Your Workflow
```bash
# Clone the repository (if you haven't)
git clone /Users/mashfiqurrahman/Workspace/wizardsofts/quant-flow
cd quant-flow

# For your first task, create a worktree
# Example for P0.1.2 (Directory structure):
git worktree add ../quant-flow-work/P0.1.2 -b feature/P0.1.2
cd ../quant-flow-work/P0.1.2

# Work on your task...
# When done, commit and create MR (see AGENT.md)
```

### Step 4: Follow the Workflow
1. ✅ Pre-work validation (will be available after P0.4.2)
2. ✅ Create worktree
3. ✅ Implement task
4. ✅ Post-work validation (will be available after P0.4.2)
5. ✅ Create MR
6. ✅ Move to next task

---

## 👨‍💻 For Human Developers

### Understanding the Project

**What is Quant-Flow?**
A modern quantitative trading system for the Dhaka Stock Exchange (DSE) featuring:
- Dual-mode architecture (fast deterministic + LLM-enhanced)
- Complete swing trading system (entry + exit signals)
- Multi-agent development with Claude Code, GitHub Copilot, Gemini

**Why multi-agent development?**
- Parallel execution of ~220 tasks
- 10-12 weeks vs 14.5 weeks with single developer
- Specialized agents for different work (logic, infrastructure, testing)

### Review the Plans

1. **High-level overview:**
   ```bash
   cat README.md
   ```

2. **Detailed implementation plan:**
   ```bash
   cat docs/IMPROVEMENT_PLAN_V2.md
   cat docs/IMPROVEMENT_PLAN_V2_PHASE2.md
   cat docs/IMPROVEMENT_PLAN_V2_PHASE3.md
   cat docs/IMPROVEMENT_PLAN_V2_PHASES4-6.md
   ```

3. **Task breakdown:**
   ```bash
   cat tasks/README.md
   cat tasks/TASK_GENERATION_STATUS.md
   ```

### Monitor Progress

**Current Status:**
- Phase 0: In Progress (2/15 tasks complete)
- Phase 1-6: Not started

**Track progress:**
```bash
# See dependency graph
cat tasks/dependency_graph.yaml

# See agent workload distribution
cat tasks/agent_assignments.yaml

# Check what's been completed
git log --oneline
```

### Set Up GitLab (Coming in Phase 0)

After Phase 0 task P0.4.1 completes:
```bash
# Initialize GitLab project
python scripts/gitlab_setup/init_project.py \
  --project-url https://gitlab.com/wizardsofts/quant-flow \
  --token $GITLAB_TOKEN \
  --phases 0

# This will:
# - Create epics for each phase
# - Create ~220 issues from YAML files
# - Set up labels and milestones
# - Create project boards
```

---

## 📊 Current State

### What's Ready
✅ Repository initialized at `/Users/mashfiqurrahman/Workspace/wizardsofts/quant-flow`
✅ Git repository with main branch
✅ Complete task breakdown (220 tasks, 585 hours)
✅ Multi-agent coordination protocols
✅ Planning documentation
✅ Phase 0 tasks defined (16 hours)

### What's Next (Phase 0 - 16 hours)

**STORY-0.1: Repository Setup** (4 hours)
- [x] P0.1.1: Initialize Git repository ✅
- [ ] P0.1.2: Create directory structure
- [ ] P0.1.3: Set up pre-commit hooks
- [ ] P0.1.4: Configure GitLab CI/CD skeleton

**STORY-0.2: Python Environment** (5 hours)
- [ ] P0.2.1: Create pyproject.toml
- [ ] P0.2.2: Create requirements files
- [ ] P0.2.3: Create .env.example
- [ ] P0.2.4: Set up pytest configuration

**STORY-0.3: Documentation** (4 hours)
- [x] P0.3.1: AGENT.md with multi-agent guidelines ✅
- [ ] P0.3.2: Create GitLab templates
- [ ] P0.3.3: Create test templates

**STORY-0.4: Automation Scripts** (3 hours)
- [ ] P0.4.1: GitLab initialization script
- [ ] P0.4.2: Agent workflow scripts
- [ ] P0.4.3: Dependency graph validator

**Estimated Completion:** 2 days with 3 agents working in parallel

---

## 🔧 Prerequisites (Install These)

### Required
- **Python 3.11+**
  ```bash
  python3 --version  # Should be 3.11 or higher
  ```

- **PostgreSQL 14+**
  ```bash
  brew install postgresql@14  # macOS
  # Or use Docker: docker run -d postgres:14
  ```

- **Redis 7+**
  ```bash
  brew install redis  # macOS
  # Or use Docker: docker run -d redis:7
  ```

- **Ollama** (for LLM backend)
  ```bash
  # Install from https://ollama.ai
  ollama pull qwen3:1.7b
  ollama pull mistral:7b
  ollama pull qwen2.5-coder:7b
  ```

### Optional (for development)
- **GitLab CLI**
  ```bash
  brew install glab  # macOS
  ```

- **pre-commit**
  ```bash
  pip install pre-commit
  ```

---

## 📁 Repository Structure (After Phase 0)

```
quant-flow/
├── .git/                      # Git repository
├── .gitignore                 # Python, IDE, secrets
├── README.md                  # Project overview
├── AGENT.md                   # Multi-agent coordination
├── GETTING_STARTED.md         # This file
│
├── tasks/                     # Task management
│   ├── README.md             # Workflow guide
│   ├── phase_0_initialization.yaml
│   ├── phase_1_foundation.yaml  # (To be generated)
│   ├── dependency_graph.yaml
│   └── agent_assignments.yaml
│
├── docs/                      # Planning documents
│   ├── IMPROVEMENT_PLAN_V2*.md
│   ├── EXTERNAL_REVIEW_INTEGRATION.md
│   └── SWING_TRADING_ENHANCEMENTS.md
│
├── src/quantflow/            # (Created in Phase 0)
│   ├── __init__.py
│   ├── fast_track/
│   ├── signals/
│   └── ...
│
├── tests/                    # (Created in Phase 0)
│   ├── unit/
│   ├── integration/
│   └── templates/
│
├── scripts/                  # (Created in Phase 0)
│   ├── gitlab_setup/
│   └── agent_workflow/
│
├── pyproject.toml           # (Created in P0.2.1)
├── requirements.txt         # (Created in P0.2.2)
└── .env.example            # (Created in P0.2.3)
```

---

## 🎯 Quick Commands Reference

### For Agents
```bash
# Get your next task (after P0.4.2)
python scripts/agent_workflow/get_next_task.py --agent <your-name>

# Pre-work validation
python scripts/agent_workflow/pre_work_check.py --task-id <task-id>

# Post-work validation
python scripts/agent_workflow/post_work_check.py --task-id <task-id>

# Create worktree
git worktree add ../quant-flow-work/<task-id> -b feature/<task-id>
```

### For Monitoring
```bash
# Check git status
git status

# View commit history
git log --oneline --graph

# List all worktrees
git worktree list

# View tasks by agent
grep "assigned_agent:" tasks/*.yaml
```

---

## 🚦 Phase Gates

Before proceeding to Phase 1, these must pass:

✅ All Phase 0 tasks closed
✅ Development environment ready (`pip install -e .[dev]`)
✅ Linting configured (`pre-commit run --all-files`)
✅ Tests can be collected (`pytest --co -q`)

---

## 📞 Need Help?

### For Agents
- Read [AGENT.md](AGENT.md) for workflow details
- Check [tasks/README.md](tasks/README.md) for task management
- Review task YAML files for acceptance criteria

### For Humans
- Review planning docs in `docs/`
- Check [tasks/TASK_GENERATION_STATUS.md](tasks/TASK_GENERATION_STATUS.md)
- See architecture in `README.md`

---

## 🎉 Ready to Start!

**Agents:** Pick up your first assigned task from [tasks/phase_0_initialization.yaml](tasks/phase_0_initialization.yaml)

**Humans:** Watch the agents work, or jump in to help with manual tasks (GitLab setup, database configuration)

**Next milestone:** Complete Phase 0 → Phase 1 foundation (security, database, data quality)

---

**Let's build Quant-Flow!** 🚀

From data to decisions, automatically.
