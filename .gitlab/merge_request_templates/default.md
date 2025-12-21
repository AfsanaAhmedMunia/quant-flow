## Merge Request Summary

**Task ID:** <!-- e.g., P2.1.1a -->
**Task Title:** <!-- Brief title -->
**Assigned Agent:** <!-- claude-code, copilot, or gemini -->
**Related Issue:** #<!-- Issue number -->

### What does this MR do?

<!-- Brief description of changes (2-3 sentences) -->

### Why is this change needed?

<!-- Business justification or technical reason -->

---

## Changes Made

### Files Modified
<!-- List all changed files with brief description -->

#### New Files
- `path/to/new_file.py` - <!-- Purpose -->

#### Modified Files
- `path/to/existing_file.py` - <!-- What changed -->

#### Deleted Files
- `path/to/old_file.py` - <!-- Why deleted -->

### Summary of Changes
<!-- Bullet points of key changes -->
-
-
-

---

## Testing Performed

### Unit Tests
- [ ] All unit tests pass: `pytest tests/unit/test_*.py -v`
- [ ] New tests added for new functionality
- [ ] Code coverage >80%: `pytest --cov=src/<module> --cov-report=term`

**Test Results:**
```
<!-- Paste test output here -->
```

### Integration Tests
- [ ] Integration tests pass (if applicable): `pytest tests/integration/ -v`
- [ ] No regressions in existing functionality

**Integration Test Results:**
```
<!-- Paste test output if applicable -->
```

### Manual Testing
<!-- Describe manual testing performed -->
- [ ] Step 1:
- [ ] Step 2:
- [ ] Step 3:

**Manual Test Results:**
<!-- Describe what you observed -->

---

## Code Quality Checks

### Linting & Formatting
- [ ] Ruff linting passes: `ruff check .`
- [ ] Black formatting applied: `black --check .`
- [ ] isort imports sorted: `isort --check .`

**Linting Output:**
```
<!-- Paste output or "All checks passed" -->
```

### Type Checking
- [ ] Mypy type checking passes: `mypy src/<module>`
- [ ] No type errors introduced

**Type Check Output:**
```
<!-- Paste output or "All checks passed" -->
```

### Pre-commit Hooks
- [ ] All pre-commit hooks pass
- [ ] No merge conflict markers

---

## Documentation

- [ ] Docstrings added/updated for all public methods
- [ ] README updated (if user-facing changes)
- [ ] AGENT.md updated (if workflow changes)
- [ ] PROJECT_HANDOFF.md updated with task completion

**Documentation Changes:**
<!-- List any documentation updates -->
-

---

## Performance Impact

### Performance Considerations
<!-- Describe any performance implications -->
- **Expected impact:** <!-- None | Positive | Negative -->
- **Benchmarks:** <!-- If performance tests run -->

**Performance Test Results:**
```
<!-- Paste benchmark results if applicable -->
```

---

## Database Changes

### Migrations
- [ ] No database changes
- [ ] New migration created: `alembic revision -m "description"`
- [ ] Migration tested: `alembic upgrade head`
- [ ] Rollback tested: `alembic downgrade -1`

**Migration Files:**
<!-- List migration files if any -->
-

---

## Dependencies

### New Dependencies
<!-- List any new packages added -->
- `package-name==version` - <!-- Purpose -->

### Dependency Updates
<!-- List any updated packages -->
- `package-name` (from X to Y) - <!-- Reason for update -->

---

## Breaking Changes

### API Changes
- [ ] No breaking changes
- [ ] Breaking changes documented below

**Breaking Changes:**
<!-- Describe any breaking changes and migration path -->
-

### Deprecations
<!-- List any deprecated features -->
-

---

## Security Considerations

- [ ] No security implications
- [ ] Security review completed
- [ ] No secrets committed
- [ ] Input validation added
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (if applicable)

**Security Notes:**
<!-- Describe security considerations -->
-

---

## Reviewer Checklist

**For the code reviewer:**

### Code Review
- [ ] Code follows AGENT.md guidelines
- [ ] Logic is clear and well-documented
- [ ] No obvious bugs or issues
- [ ] Error handling is appropriate
- [ ] No code duplication
- [ ] Functions/methods have single responsibility

### Testing Review
- [ ] Tests are comprehensive
- [ ] Tests cover edge cases
- [ ] Test names are descriptive
- [ ] Mocks are used appropriately

### Architecture Review
- [ ] Changes align with overall architecture
- [ ] No unnecessary complexity
- [ ] Follows existing patterns
- [ ] Scalability considered

### Documentation Review
- [ ] All acceptance criteria met
- [ ] Documentation is clear
- [ ] Examples provided (if needed)

---

## Deployment Notes

### Deployment Steps
<!-- Special deployment instructions if needed -->
1.
2.
3.

### Rollback Plan
<!-- How to rollback if issues occur -->
1.
2.

### Environment Variables
<!-- New or modified environment variables -->
- `ENV_VAR_NAME` - <!-- Purpose and default value -->

---

## Screenshots / Recordings

<!-- If UI changes, add screenshots or screen recordings -->
### Before
<!-- Screenshot or N/A -->

### After
<!-- Screenshot or N/A -->

---

## Additional Context

### Design Decisions
<!-- Explain any significant design choices -->
-

### Future Improvements
<!-- What could be improved in future MRs -->
-

### Known Limitations
<!-- Any known limitations or technical debt -->
-

---

## Agent Sign-Off

**Agent:** <!-- claude-code | copilot | gemini -->
**Completion Date:** <!-- YYYY-MM-DD HH:MM -->
**Time Spent:** <!-- hours -->

**Agent Notes:**
<!-- Any notes from the agent who implemented this -->
-

---

## Related Issues & MRs

**Closes:** #<!-- Issue number -->
**Related to:** #<!-- Related issues or MRs -->
**Blocks:** #<!-- Issues/MRs that depend on this -->
**Blocked by:** #<!-- Issues/MRs this depends on -->

---

## Checklist Summary

**Before requesting review:**
- [ ] All tests pass
- [ ] All code quality checks pass
- [ ] Documentation complete
- [ ] No security issues
- [ ] Acceptance criteria met
- [ ] PROJECT_HANDOFF.md updated
- [ ] Commit messages follow format

**Merge criteria:**
- [ ] Approved by reviewer
- [ ] CI/CD pipeline passes
- [ ] No merge conflicts
- [ ] All discussions resolved

---

**🤖 Generated with [Claude Code](https://claude.com/claude-code)**

**Co-Authored-By:** Claude Sonnet 4.5 <noreply@anthropic.com>
