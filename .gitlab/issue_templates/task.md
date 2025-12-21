## Task Overview

**Task ID:** <!-- e.g., P2.1.1a -->
**Title:** <!-- Brief, descriptive title -->
**Assigned Agent:** <!-- claude-code, copilot, or gemini -->
**Estimated Time:** <!-- In hours -->

### Context

#### What needs to be done?
<!-- Describe the task clearly -->

#### Why is this important?
<!-- Business value, architectural reason, or dependency -->

#### Dependencies
<!-- List prerequisite tasks that must be completed first -->
- [ ] Task ID:  <!-- e.g., P0.2.1 - pyproject.toml -->
- [ ] Task ID:  <!-- Add more as needed -->

---

## Technical Specifications

### Files to Create/Modify
<!-- List specific files affected by this task -->
- `path/to/file.py` - <!-- Purpose -->
- `path/to/test.py` - <!-- Test file -->

### Implementation Approach
<!-- High-level approach or algorithm -->

### Key Design Decisions
<!-- Any important architectural or design choices -->

---

## Acceptance Criteria

**This task is complete when ALL of the following are true:**

- [ ] <!-- Specific, testable criterion 1 -->
- [ ] <!-- Specific, testable criterion 2 -->
- [ ] <!-- Specific, testable criterion 3 -->
- [ ] All unit tests pass
- [ ] Code coverage >80% for new code
- [ ] Ruff linting passes
- [ ] Mypy type checking passes (if applicable)
- [ ] Documentation updated (docstrings, README, etc.)
- [ ] Merge request created

---

## Pre-Work Checklist

**Run BEFORE starting work on this task:**

- [ ] Read [AGENT.md](../AGENT.md) for agent guidelines
- [ ] Run `python scripts/agent_workflow/pre_work_check.py --task-id <TASK-ID>`
- [ ] Verify all dependencies are complete
- [ ] Create git worktree: `git worktree add ../agent-work/<TASK-ID> -b feature/<TASK-ID>`
- [ ] Review related code/files
- [ ] Understand the bigger picture (how this fits into the phase)

---

## Post-Work Checklist

**Run AFTER completing implementation:**

- [ ] All acceptance criteria met
- [ ] Run `pytest <test_file> -v` - all tests pass
- [ ] Run `ruff check <changed_files>` - no errors
- [ ] Run `mypy <changed_files>` - no type errors (if applicable)
- [ ] Run `python scripts/agent_workflow/post_work_check.py --task-id <TASK-ID>`
- [ ] Code coverage check: `pytest --cov=src/<module> --cov-report=term`
- [ ] Update [PROJECT_HANDOFF.md](../PROJECT_HANDOFF.md) with completion notes
- [ ] Git commit with proper message format
- [ ] Create merge request using `python scripts/gitlab_setup/create_mr.py --task-id <TASK-ID>`
- [ ] Add `~status::ready-for-review` label

---

## Agent Notes

### Work Log
<!-- Agent: Add timestamps and progress notes as you work -->

**[YYYY-MM-DD HH:MM]** Started work
-

**[YYYY-MM-DD HH:MM]** Progress update
-

**[YYYY-MM-DD HH:MM]** Completed
-

### Challenges Encountered
<!-- Document any blockers, unexpected issues, or design decisions made -->

### Questions for Review
<!-- Any questions or clarifications needed during code review -->

---

## Related Resources

### Documentation
<!-- Link to relevant docs, design docs, or external resources -->
-

### Similar Tasks
<!-- Link to related tasks or reference implementations -->
-

### Testing Strategy
<!-- Describe the testing approach for this task -->
- **Unit tests:** <!-- What to test -->
- **Integration tests:** <!-- If applicable -->
- **Manual testing:** <!-- Steps to verify -->

---

## Labels

<!-- DO NOT EDIT - Labels are auto-applied by automation scripts -->

- `~agent::<agent-name>` - Assigned agent
- `~phase::<N>` - Phase number
- `~type::<feature|bugfix|test|docs>` - Task type
- `~priority::<critical|high|medium|low>` - Priority level
- `~status::<todo|in-progress|ready-for-review|done>` - Current status

---

## Time Tracking

**Estimated:** <!-- hours --> h
**Actual:** <!-- Fill in when complete --> h
**Start Date:** <!-- YYYY-MM-DD -->
**Completion Date:** <!-- YYYY-MM-DD -->

---

## Merge Request

**MR Link:** <!-- Auto-filled by create_mr.py script -->
**MR Status:** <!-- Open | Merged | Closed -->
**Merged By:** <!-- Agent or human who merged -->
**Merged At:** <!-- YYYY-MM-DD HH:MM -->

---

**Remember:** Follow [AGENT.md](../AGENT.md) guidelines for multi-agent coordination!
