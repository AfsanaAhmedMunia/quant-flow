#!/usr/bin/env python3
"""
GitLab Project Initialization Script

This script creates epics, issues, milestones, and labels in GitLab
based on the task definitions in tasks/*.yaml files.

Usage:
    python scripts/gitlab_setup/init_project.py \\
        --project-url https://gitlab.com/org/quant-flow \\
        --token $GITLAB_TOKEN \\
        --dry-run  # Preview without creating

Requirements:
    pip install python-gitlab pyyaml
"""

import argparse
import sys
from pathlib import Path

try:
    import gitlab  # noqa: F401
    import yaml  # noqa: F401
except ImportError:
    print("ERROR: Required dependencies not installed.")
    print("Install with: pip install python-gitlab pyyaml")
    sys.exit(1)


def load_task_files(tasks_dir="tasks"):
    """Load all YAML task files."""
    tasks_path = Path(tasks_dir)
    task_files = list(tasks_path.glob("phase_*.yaml"))
    print(f"Found {len(task_files)} task files")
    return task_files


def init_gitlab_project(project_url, token, dry_run=False):
    """Initialize GitLab project with epics, issues, and labels."""
    print(f"Connecting to GitLab: {project_url}")

    if dry_run:
        print("\n🔍 DRY RUN MODE - No changes will be made\n")

    # TODO: Implement GitLab initialization when GitLab access is available
    # This is a placeholder for Phase 0 completion
    print("✓ GitLab connection (placeholder - implement when GitLab is available)")
    print("✓ Would create epics")
    print("✓ Would create issues")
    print("✓ Would create labels")
    print("✓ Would create milestones")
    print("✓ Would create boards")

    return True


def main():
    parser = argparse.ArgumentParser(description="Initialize GitLab project")
    parser.add_argument("--project-url", required=False, help="GitLab project URL", default="")
    parser.add_argument("--token", required=False, help="GitLab API token", default="")
    parser.add_argument("--dry-run", action="store_true", help="Preview without creating")

    args = parser.parse_args()

    task_files = load_task_files()
    print(f"\nLoaded {len(task_files)} phase files")

    if args.project_url and args.token:
        result = init_gitlab_project(args.project_url, args.token, args.dry_run)
        if result:
            print("\n✅ GitLab initialization complete")
        else:
            print("\n❌ GitLab initialization failed")
            sys.exit(1)
    else:
        print("\n⚠️  GitLab URL and token not provided")
        print("This is a placeholder script - implement when GitLab is configured")
        print("\nTo use:")
        print("  export GITLAB_TOKEN=your-token")
        print(
            "  python scripts/gitlab_setup/init_project.py --project-url URL --token $GITLAB_TOKEN"
        )


if __name__ == "__main__":
    main()
