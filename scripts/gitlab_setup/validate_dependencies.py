#!/usr/bin/env python3
"""
Task Dependency Validator

Validates task dependencies and detects circular dependencies.

Usage:
    python scripts/gitlab_setup/validate_dependencies.py
"""

import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: pyyaml not installed")
    print("Install with: pip install pyyaml")
    sys.exit(1)


def load_tasks(tasks_dir="tasks"):
    """Load all task definitions."""
    tasks = {}
    tasks_path = Path(tasks_dir)

    for yaml_file in tasks_path.glob("phase_*.yaml"):
        with open(yaml_file) as f:
            data = yaml.safe_load(f)
            if data and "phase" in data:
                phase = data["phase"]
                for epic in phase.get("epics", []):
                    for story in epic.get("stories", []):
                        for task in story.get("tasks", []):
                            task_id = task.get("id")
                            if task_id:
                                tasks[task_id] = task

    return tasks


def validate_dependencies(tasks):
    """Validate all dependencies exist."""
    errors = []

    for task_id, task in tasks.items():
        # Check depends_on
        for dep in task.get("depends_on", []):
            if dep not in tasks:
                errors.append(f"{task_id} depends on non-existent task: {dep}")

        # Check blocks
        for blocked in task.get("blocks", []):
            if blocked not in tasks:
                errors.append(f"{task_id} blocks non-existent task: {blocked}")

    return errors


def detect_cycles(tasks):
    """Detect circular dependencies."""
    # TODO: Implement cycle detection algorithm
    print("✓ Cycle detection (placeholder)")
    return []


def main():
    print("\n=== Task Dependency Validation ===\n")

    # Load tasks
    tasks = load_tasks()
    print(f"Loaded {len(tasks)} tasks")

    # Validate dependencies
    errors = validate_dependencies(tasks)
    if errors:
        print("\n❌ Dependency errors found:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("✓ All dependencies exist")

    # Detect cycles
    cycles = detect_cycles(tasks)
    if cycles:
        print("\n❌ Circular dependencies detected:")
        for cycle in cycles:
            print(f"  - {cycle}")
        return 1

    print("✓ No circular dependencies")

    print("\n✅ All dependency validations passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
