#!/usr/bin/env python3
"""Initialize a persistent continuous-testing campaign without overwriting history."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


DIRECTORIES = ("screenshots", "evidence", "findings")


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def templates(timestamp: str) -> dict[str, str]:
    return {
        "TEST_PLAN.md": f"""# Test Plan

- Created at: {timestamp}
- Campaign status: Active

## Objective and scope

## Authorization and safety boundaries

## Environment and startup

## Test map

## Oracles and observability

## Risk ranking

## Data and cleanup limits

## Current round strategy
""",
        "PROGRESS.md": f"""# Progress

- Current round: 1
- Completed in round: 0
- Total executed cases: 0
- Total findings: 0
- Open critical/high findings: 0
- Active blockers: 0
- Updated at: {timestamp}

## Round summaries
""",
        "CURRENT_STATE.md": f"""# Current State

- Round: 1
- Phase: initialization
- Module: pending selection
- Active batch: pending design
- Last confirmed step: none
- Completed in round: 0
- Total executed cases: 0
- Total findings: 0
- Open critical/high findings: 0
- Active blockers: none
- Environment: unknown
- Code version: unknown
- Next action: map the application and select the first bounded batch
- Resume command or entry point: none
- Updated at: {timestamp}
""",
        "COVERAGE.md": """# Coverage

| Module | Happy path | Input boundary | Failure recovery | State consistency | Combination/concurrency | Authorization/isolation | Stability/resources | Confidence | Last tested | Evidence and next gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
""",
        "FINDINGS.md": """# Findings Index

| ID | Title | Severity | Module | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
""",
        "TEST_HISTORY.md": """# Test History

| Time | Round | Batch | Module | Version/environment | Strategy | Result | Finding IDs | Evidence | Cleanup |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
""",
        "REGRESSION_QUEUE.md": """# Regression Queue

| Finding or behavior | Priority | Trigger or due condition | Environments | Last result | Next action |
| --- | --- | --- | --- | --- | --- |
""",
        "BLOCKED_ITEMS.md": """# Blocked Items

| ID | Test item | Cause | Recovery attempted | Unlock condition | Owner | Next review |
| --- | --- | --- | --- | --- | --- | --- |
""",
    }


def ensure_directory(path: Path) -> bool:
    if path.is_symlink():
        raise RuntimeError(f"refusing symbolic link for state directory: {path}")
    if path.exists():
        if not path.is_dir():
            raise RuntimeError(f"expected directory but found file: {path}")
        return False
    path.mkdir()
    return True


def create_file(path: Path, content: str) -> bool:
    if path.is_symlink():
        raise RuntimeError(f"refusing symbolic link for state file: {path}")
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
    except FileExistsError:
        if not path.is_file():
            raise RuntimeError(f"expected file but found non-file: {path}")
        return False
    return True


def initialize(project_root: Path) -> tuple[Path, list[Path], list[Path]]:
    root = project_root.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise RuntimeError(f"project root is not a directory: {root}")

    state_root = root / ".testing-loop"
    if state_root.is_symlink():
        raise RuntimeError(f"refusing symbolic link for state root: {state_root}")
    if state_root.exists() and not state_root.is_dir():
        raise RuntimeError(f"state path is not a directory: {state_root}")
    state_root.mkdir(exist_ok=True)

    created: list[Path] = []
    preserved: list[Path] = []

    for name in DIRECTORIES:
        path = state_root / name
        (created if ensure_directory(path) else preserved).append(path)

    for name, content in templates(now_iso()).items():
        path = state_root / name
        (created if create_file(path, content) else preserved).append(path)

    return state_root, created, preserved


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create missing .testing-loop state without overwriting existing history."
    )
    parser.add_argument(
        "project_root",
        nargs="?",
        default=".",
        type=Path,
        help="project root that should contain .testing-loop (default: current directory)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable output",
    )
    args = parser.parse_args()

    try:
        state_root, created, preserved = initialize(args.project_root)
    except RuntimeError as error:
        parser.exit(2, f"error: {error}\n")

    if args.json:
        print(
            json.dumps(
                {
                    "state_root": str(state_root),
                    "created": [str(path) for path in created],
                    "preserved": [str(path) for path in preserved],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"State root: {state_root}")
        print(f"Created {len(created)} item(s); preserved {len(preserved)} item(s).")
        for path in created:
            print(f"created: {path.relative_to(state_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
