# Git Worktree Guide for Multi-Agent Workflow

This guide explains how to use git worktrees for parallel development with multiple AI agents.

## What is a Git Worktree?

A git worktree allows you to check out multiple branches simultaneously in different directories. This is essential for multi-agent parallel development to avoid conflicts.

## Setup

### Creating a Worktree

```bash
# Create a new worktree for a feature branch
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a

# Navigate to the worktree
cd ../agent-work/P2.1.1a
```

### Working in a Worktree

```bash
# Your worktree is an isolated workspace
# Make changes, commit as normal
git add .
git commit -m "feat(P2.1.1a): Implement feature"

# Push to remote
git push origin feature/P2.1.1a
```

### Cleaning Up Worktrees

```bash
# When done with work, return to main repo
cd /path/to/quant-flow

# Remove the worktree
git worktree remove ../agent-work/P2.1.1a

# Or force remove if there are uncommitted changes
git worktree remove ../agent-work/P2.1.1a --force
```

## Best Practices

### 1. Naming Convention

```bash
# Use task ID in branch and directory name
git worktree add ../agent-work/<TASK-ID> -b feature/<TASK-ID>

# Examples:
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
git worktree add ../agent-work/P3.2.4b -b feature/P3.2.4b
```

### 2. Directory Structure

```
/Users/mashfiqurrahman/Workspace/wizardsofts/
├── quant-flow/              # Main repository
└── agent-work/              # Worktrees directory (gitignored)
    ├── P2.1.1a/             # Worktree for task P2.1.1a
    ├── P2.1.1b/             # Worktree for task P2.1.1b
    └── P3.2.4a/             # Worktree for task P3.2.4a
```

The `agent-work/` directory is automatically ignored by git (see `.gitignore`).

### 3. List Active Worktrees

```bash
# See all active worktrees
git worktree list

# Example output:
# /Users/.../quant-flow              566c49a [main]
# /Users/.../agent-work/P2.1.1a      abc1234 [feature/P2.1.1a]
```

### 4. Prune Deleted Worktrees

```bash
# Clean up references to manually deleted worktrees
git worktree prune
```

## Multi-Agent Workflow

### Agent Starting Work

1. Query GitLab for next task
   ```bash
   python scripts/agent_workflow/get_next_task.py --agent claude-code
   ```

2. Run pre-work validation
   ```bash
   python scripts/agent_workflow/pre_work_check.py --task-id P2.1.1a
   ```

3. Create worktree
   ```bash
   git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
   cd ../agent-work/P2.1.1a
   ```

4. Do the work
   - Implement feature
   - Write tests
   - Run validation

5. Run post-work validation
   ```bash
   python scripts/agent_workflow/post_work_check.py --task-id P2.1.1a
   ```

6. Commit and push
   ```bash
   git add .
   git commit -m "feat(P2.1.1a): Description"
   git push origin feature/P2.1.1a
   ```

7. Create merge request
   ```bash
   python scripts/gitlab_setup/create_mr.py --task-id P2.1.1a
   ```

8. Clean up worktree
   ```bash
   cd /path/to/quant-flow
   git worktree remove ../agent-work/P2.1.1a
   ```

### Parallel Work by Multiple Agents

Agent 1 (Claude Code):
```bash
# Working on P2.1.1a in worktree
cd ../agent-work/P2.1.1a
# ... implementing core logic
```

Agent 2 (GitHub Copilot):
```bash
# Working on P2.2.1b in different worktree
cd ../agent-work/P2.2.1b
# ... implementing API endpoint
```

Agent 3 (Gemini):
```bash
# Working on P2.1.1g in different worktree
cd ../agent-work/P2.1.1g
# ... writing tests
```

All three can work simultaneously without conflicts!

## Troubleshooting

### Problem: Worktree already exists

```bash
# Error: 'feature/P2.1.1a' is already checked out at '../agent-work/P2.1.1a'

# Solution: Remove the existing worktree first
git worktree remove ../agent-work/P2.1.1a
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
```

### Problem: Branch already exists

```bash
# Error: A branch named 'feature/P2.1.1a' already exists

# Solution 1: Use existing branch
git worktree add ../agent-work/P2.1.1a feature/P2.1.1a

# Solution 2: Delete old branch and recreate
git branch -D feature/P2.1.1a
git worktree add ../agent-work/P2.1.1a -b feature/P2.1.1a
```

### Problem: Uncommitted changes in worktree

```bash
# Can't remove worktree due to uncommitted changes

# Solution 1: Commit or stash changes
cd ../agent-work/P2.1.1a
git add .
git commit -m "WIP: Save work"

# Solution 2: Force remove (loses changes!)
git worktree remove ../agent-work/P2.1.1a --force
```

## Advanced Usage

### Moving Between Worktrees

```bash
# Create alias for quick navigation
alias cdwork='cd /Users/mashfiqurrahman/Workspace/wizardsofts/agent-work'

# Usage
cdwork
cd P2.1.1a
```

### Sharing Git Objects

Worktrees share the same `.git` directory, so:
- All worktrees see the same branches
- All worktrees share the same remotes
- Fetching in one worktree updates all
- Tags are shared across worktrees

### Locked Worktrees

```bash
# Lock a worktree to prevent accidental removal
git worktree lock ../agent-work/P2.1.1a --reason "Critical work in progress"

# Unlock when ready
git worktree unlock ../agent-work/P2.1.1a
```

## References

- Official Git Worktree Docs: https://git-scm.com/docs/git-worktree
- AGENT.md: Multi-agent coordination guidelines
- GitLab Workflow: See `.gitlab/` templates
