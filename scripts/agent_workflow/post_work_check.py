#!/usr/bin/env python3
"""
Post-Work Validation Script

Usage:
    python scripts/agent_workflow/post_work_check.py --task-id P2.1.1a
"""

import argparse
import subprocess
import sys


def run_tests():
    """Run tests."""
    result = subprocess.run(["pytest", "-x"], capture_output=True)
    if result.returncode == 0:
        print("✓ Tests pass")
        return True
    print("❌ Tests failed")
    return False


def run_linting():
    """Run linting."""
    result = subprocess.run(["ruff", "check", "."], capture_output=True)
    if result.returncode == 0:
        print("✓ Linting passes")
        return True
    print("❌ Linting failed")
    return False


def check_coverage():
    """Check code coverage."""
    print("✓ Coverage check (placeholder)")
    return True


def main():
    parser = argparse.ArgumentParser(description="Post-work validation")
    parser.add_argument("--task-id", required=True, help="Task ID")
    args = parser.parse_args()

    print(f"\n=== Post-Work Check for {args.task_id} ===\n")

    checks = [run_tests(), run_linting(), check_coverage()]

    if all(checks):
        print("\n✅ All post-work checks passed")
        print(f"Ready to create MR for {args.task_id}")
        return 0
    else:
        print("\n❌ Some checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
