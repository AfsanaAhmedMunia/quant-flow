# Code Style & Conventions
- Python 3.11+, PEP8; line length 100 (Black/Ruff/isort configs in pyproject.toml).
- Formatting: Black; Imports: isort (black profile); Lint: Ruff (rules E,W,F,I,N,UP,B,C4,SIM; ignore E501,B008,B905; __init__.py allow F401; tests allow S101). Type checking: mypy (strict-ish; no implicit optional; check_untyped_defs; ignore missing imports). Use type hints for public methods.
- Naming: Classes PascalCase; functions/methods snake_case; constants UPPER_SNAKE; private methods _snake_case.
- Agents must not mutate state; use deepcopy patterns (per AGENT.md).
- AnalysisResult metadata: include experience_id, tools_used, confidence_factors, provenance, learning_granularity, notes; classify errors via ErrorType enum.
- Architecture guidance: DomainAgent.analyze() pure; process() thin shim; require >=2 tools for confidence>0.6; no side effects.
- Task YAML updates mandatory: add status IN_PROGRESS/COMPLETE with dates; mark acceptance criteria checkboxes.
- Git worktrees required per task; merge conflicts resolved only by Claude Code (others must escalate).
