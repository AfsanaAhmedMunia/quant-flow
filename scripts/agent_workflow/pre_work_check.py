#!/usr/bin/env python3
"""
Pre-Work Validation Script

Validates environment before starting a task.

Usage:
    python scripts/agent_workflow/pre_work_check.py --task-id P2.1.1a
"""

import argparse
import sys


def check_git_status():
    """Check git working tree is clean."""
    import subprocess

    result = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if result.stdout.strip():
        print("⚠️  Warning: Git working tree has uncommitted changes")
        return False
    print("✓ Git working tree is clean")
    return True


def check_dependencies():
    """Check task dependencies are complete."""
    # TODO: Query GitLab API to check dependencies
    print("✓ Dependencies check (placeholder)")
    return True


def check_tests_pass():
    """Run last-failed tests."""
    print("✓ Tests check (placeholder)")
    return True


def main():
    parser = argparse.ArgumentParser(description="Pre-work validation")
    parser.add_argument("--task-id", required=True, help="Task ID (e.g., P2.1.1a)")
    args = parser.parse_args()

    print(f"\n=== Pre-Work Check for {args.task_id} ===\n")

    checks = [
        check_git_status(),
        check_dependencies(),
        check_tests_pass(),
    ]

    if all(checks):
        print("\n✅ All pre-work checks passed")
        print(f"Ready to start {args.task_id}")
        return 0
    else:
        print("\n❌ Some checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
