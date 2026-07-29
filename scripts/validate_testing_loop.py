#!/usr/bin/env python3
"""Validate a .testing-loop campaign's structure and cross-file invariants."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit


REQUIRED_FILES = (
    "TEST_PLAN.md",
    "PROGRESS.md",
    "CURRENT_STATE.md",
    "COVERAGE.md",
    "FINDINGS.md",
    "TEST_HISTORY.md",
    "REGRESSION_QUEUE.md",
    "BLOCKED_ITEMS.md",
)
REQUIRED_DIRECTORIES = ("screenshots", "evidence", "findings")
REQUIRED_MARKERS = {
    "TEST_PLAN.md": (
        "# Test Plan",
        "## Objective and scope",
        "## Authorization and safety boundaries",
        "## Environment and startup",
        "## Test map",
        "## Oracles and observability",
        "## Risk ranking",
        "## Data and cleanup limits",
        "## Current round strategy",
    ),
    "PROGRESS.md": ("# Progress", "## Round summaries"),
    "CURRENT_STATE.md": ("# Current State",),
    "COVERAGE.md": (
        "# Coverage",
        "| Module | Happy path | Input boundary | Failure recovery |",
    ),
    "FINDINGS.md": (
        "# Findings Index",
        "| ID | Title | Severity | Module | Status | Evidence |",
    ),
    "TEST_HISTORY.md": (
        "# Test History",
        "| Time | Round | Batch | Module | Version/environment |",
    ),
    "REGRESSION_QUEUE.md": (
        "# Regression Queue",
        "| Finding or behavior | Priority | Trigger or due condition |",
    ),
    "BLOCKED_ITEMS.md": (
        "# Blocked Items",
        "| ID | Test item | Cause | Recovery attempted |",
    ),
}
CURRENT_FIELDS = (
    "Round",
    "Phase",
    "Module",
    "Active batch",
    "Last confirmed step",
    "Completed in round",
    "Total executed cases",
    "Total findings",
    "Open critical/high findings",
    "Active blockers",
    "Environment",
    "Code version",
    "Next action",
    "Resume command or entry point",
    "Updated at",
)
PROGRESS_FIELDS = (
    "Current round",
    "Completed in round",
    "Total executed cases",
    "Total findings",
    "Open critical/high findings",
    "Active blockers",
    "Updated at",
)
FINDING_FIELDS = (
    "Status",
    "Discovered at",
    "Module",
    "Severity",
    "Type",
    "Environment",
    "Code version",
    "Account or role",
    "Reproduction rate",
    "Regression status",
)
FINDING_HEADINGS = (
    "Preconditions",
    "Test data",
    "Reproduction steps",
    "Expected result",
    "Actual result",
    "Impact",
    "Independent verification",
    "Requests, responses, and logs",
    "Screenshots and evidence",
    "Hypothesis",
    "Follow-up tests",
    "History",
)
FINDING_RE = re.compile(r"^FINDING-(\d{4,})\.md$")
INDEX_REF_RE = re.compile(r"findings/(FINDING-\d{4,}\.md)")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
BATCH_RE = re.compile(r"\bBATCH-\d{4,}\b")
VALID_STATUSES = {
    "Candidate",
    "Open",
    "Reproduced",
    "Intermittent",
    "Blocked",
    "Fixed pending regression",
    "Regression passed",
    "Closed",
    "Not a product defect",
}
VALID_SEVERITIES = {"Critical", "High", "Medium", "Low", "Info"}
CLOSED_STATUSES = {"Regression passed", "Closed", "Not a product defect"}
EMPTY_TABLE_VALUES = {"", "-", "none", "n/a", "unknown", "tbd", "pending"}


def field_value(text: str, field: str) -> str | None:
    match = re.search(
        rf"(?m)^-[ \t]+{re.escape(field)}:[ \t]*([^\r\n]*)$",
        text,
    )
    return match.group(1).strip() if match else None


def contains_field(text: str, field: str) -> bool:
    value = field_value(text, field)
    return value is not None and bool(value)


def parse_nonnegative_integer(
    text: str,
    file_name: str,
    field: str,
    errors: list[str],
    minimum: int = 0,
) -> int | None:
    value = field_value(text, field)
    if value is None or not value:
        return None
    try:
        number = int(value)
    except ValueError:
        errors.append(f"{file_name} {field} is not an integer: {value!r}")
        return None
    if number < minimum:
        errors.append(f"{file_name} {field} must be >= {minimum}: {number}")
        return None
    return number


def validate_timestamp(
    value: str | None,
    label: str,
    errors: list[str],
) -> None:
    if value is None or not value:
        return
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        errors.append(f"{label} is not an ISO 8601 timestamp: {value!r}")
        return
    if parsed.utcoffset() is None:
        errors.append(f"{label} must include a timezone offset: {value!r}")


def process_is_alive(process_id: int) -> bool:
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def lock_status(path: Path) -> str:
    if path.is_symlink():
        return "invalid symbolic"
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return "absent"
    except OSError:
        return "invalid unreadable"
    if not stat.S_ISREG(metadata.st_mode):
        return "invalid non-regular"

    try:
        content = path.read_text(encoding="utf-8").strip().split()
    except (OSError, UnicodeError):
        return "invalid unreadable"

    if len(content) >= 2:
        try:
            process_id = int(content[0])
            created_at = float(content[1])
        except ValueError:
            return "stale"
        if created_at <= 0:
            return "stale"
    elif len(content) == 1:
        try:
            process_id = int(content[0])
        except ValueError:
            return "stale"
    else:
        return "stale"

    if process_id <= 0 or not process_is_alive(process_id):
        return "stale"
    return "active"


def validate_local_links(
    text: str,
    source_path: Path,
    project_root: Path,
    errors: list[str],
) -> None:
    for raw_target in MARKDOWN_LINK_RE.findall(text):
        target = raw_target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()
        if not target or target.startswith("#"):
            continue
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc:
            continue
        path_part = unquote(parsed.path)
        if not path_part:
            continue
        if Path(path_part).is_absolute():
            errors.append(f"{source_path.name} uses absolute local link: {target}")
            continue
        resolved = (source_path.parent / path_part).resolve()
        try:
            resolved.relative_to(project_root)
        except ValueError:
            errors.append(f"{source_path.name} link escapes project root: {target}")
            continue
        if not resolved.exists():
            errors.append(f"{source_path.name} points to missing local artifact: {target}")


def markdown_table_rows(text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [
            cell.strip().replace(r"\|", "|")
            for cell in re.split(r"(?<!\\)\|", stripped[1:-1])
        ]
        if not cells or all(cell.replace("-", "").strip() == "" for cell in cells):
            continue
        rows.append(cells)
    return rows


def validate(project_root: Path) -> tuple[Path, list[str], list[str]]:
    root = project_root.expanduser().resolve()
    state_root = root / ".testing-loop"
    errors: list[str] = []
    warnings: list[str] = []

    if state_root.is_symlink():
        return state_root, [f"refusing symbolic link for state root: {state_root}"], warnings
    if not state_root.is_dir():
        return state_root, [f"missing state directory: {state_root}"], warnings

    state_lock_path = state_root / ".state.lock"
    state_lock_status = lock_status(state_lock_path)
    if state_lock_status.startswith("invalid") or state_lock_status == "stale":
        errors.append(f"{state_lock_status} state lock remains: {state_lock_path}")
    elif state_lock_status == "active":
        warnings.append(f"state update lock is currently active: {state_lock_path}")

    for name in REQUIRED_DIRECTORIES:
        path = state_root / name
        if path.is_symlink():
            errors.append(f"refusing symbolic link for directory: {name}")
        elif not path.is_dir():
            errors.append(f"missing directory: {name}")

    for name in REQUIRED_FILES:
        path = state_root / name
        if path.is_symlink():
            errors.append(f"refusing symbolic link for file: {name}")
        elif not path.is_file():
            errors.append(f"missing file: {name}")

    for name, markers in REQUIRED_MARKERS.items():
        path = state_root / name
        if not path.is_file() or path.is_symlink():
            continue
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            errors.append(f"state file is empty: {name}")
            continue
        for marker in markers:
            if marker not in text:
                errors.append(f"{name} missing required structure: {marker}")
        validate_local_links(text, path, root, errors)

    current_text = ""
    progress_text = ""
    current_numbers: dict[str, int | None] = {}
    progress_numbers: dict[str, int | None] = {}
    current_path = state_root / "CURRENT_STATE.md"
    if current_path.is_file() and not current_path.is_symlink():
        current_text = current_path.read_text(encoding="utf-8")
        for field in CURRENT_FIELDS:
            if not contains_field(current_text, field):
                errors.append(f"CURRENT_STATE.md missing or empty field: {field}")
        validate_timestamp(
            field_value(current_text, "Updated at"),
            "CURRENT_STATE.md Updated at",
            errors,
        )
        current_numbers["Round"] = parse_nonnegative_integer(
            current_text,
            "CURRENT_STATE.md",
            "Round",
            errors,
            1,
        )
        for field in (
            "Completed in round",
            "Total executed cases",
            "Total findings",
            "Open critical/high findings",
        ):
            current_numbers[field] = parse_nonnegative_integer(
                current_text,
                "CURRENT_STATE.md",
                field,
                errors,
            )

    progress_path = state_root / "PROGRESS.md"
    if progress_path.is_file() and not progress_path.is_symlink():
        progress_text = progress_path.read_text(encoding="utf-8")
        for field in PROGRESS_FIELDS:
            if not contains_field(progress_text, field):
                errors.append(f"PROGRESS.md missing or empty field: {field}")
        validate_timestamp(
            field_value(progress_text, "Updated at"),
            "PROGRESS.md Updated at",
            errors,
        )
        progress_numbers["Current round"] = parse_nonnegative_integer(
            progress_text,
            "PROGRESS.md",
            "Current round",
            errors,
            1,
        )
        for field in (
            "Completed in round",
            "Total executed cases",
            "Total findings",
            "Open critical/high findings",
            "Active blockers",
        ):
            progress_numbers[field] = parse_nonnegative_integer(
                progress_text,
                "PROGRESS.md",
                field,
                errors,
            )

    if current_text and progress_text:
        comparable_fields = (
            ("Round", "Current round"),
            ("Completed in round", "Completed in round"),
            ("Total executed cases", "Total executed cases"),
            ("Total findings", "Total findings"),
            ("Open critical/high findings", "Open critical/high findings"),
        )
        for current_field, progress_field in comparable_fields:
            current_value = field_value(current_text, current_field)
            progress_value = field_value(progress_text, progress_field)
            if (
                current_value is not None
                and progress_value is not None
                and current_value != progress_value
            ):
                errors.append(
                    f"state mismatch: CURRENT_STATE.md {current_field}={current_value!r}, "
                    f"PROGRESS.md {progress_field}={progress_value!r}"
                )

    findings_root = state_root / "findings"
    finding_names: set[str] = set()
    high_open_count = 0
    if findings_root.is_dir() and not findings_root.is_symlink():
        for path in sorted(findings_root.iterdir()):
            if path.is_symlink():
                errors.append(f"refusing symbolic link in findings/: {path.name}")
                continue
            if not path.is_file():
                continue
            if not FINDING_RE.match(path.name):
                warnings.append(f"unexpected file in findings/: {path.name}")
                continue
            finding_names.add(path.name)
            text = path.read_text(encoding="utf-8")
            expected_id = path.stem
            if not re.search(rf"(?m)^#\s+{re.escape(expected_id)}:", text):
                errors.append(f"{path.name} title does not match its ID")
            for field in FINDING_FIELDS:
                if not contains_field(text, field):
                    errors.append(f"{path.name} missing or empty field: {field}")
            for heading in FINDING_HEADINGS:
                if f"## {heading}" not in text:
                    errors.append(f"{path.name} missing section: {heading}")
            status = field_value(text, "Status")
            severity = field_value(text, "Severity")
            if status and status not in VALID_STATUSES:
                errors.append(f"{path.name} has invalid Status: {status!r}")
            if severity and severity not in VALID_SEVERITIES:
                errors.append(f"{path.name} has invalid Severity: {severity!r}")
            validate_timestamp(
                field_value(text, "Discovered at"),
                f"{path.name} Discovered at",
                errors,
            )
            validate_local_links(text, path, root, errors)
            if (
                severity in {"Critical", "High"}
                and status
                and status not in CLOSED_STATUSES
            ):
                high_open_count += 1

    index_path = state_root / "FINDINGS.md"
    indexed_names: set[str] = set()
    if index_path.is_file() and not index_path.is_symlink():
        index_text = index_path.read_text(encoding="utf-8")
        index_references = INDEX_REF_RE.findall(index_text)
        indexed_names = set(index_references)
        for name, count in sorted(Counter(index_references).items()):
            if count > 1:
                errors.append(f"finding is indexed {count} times: {name}")
        for name in sorted(finding_names - indexed_names):
            errors.append(f"finding is not indexed: {name}")
        for name in sorted(indexed_names - finding_names):
            errors.append(f"index points to missing finding: {name}")

    if current_text:
        active_batch = field_value(current_text, "Active batch") or ""
        plan_path = state_root / "TEST_PLAN.md"
        history_path = state_root / "TEST_HISTORY.md"
        plan_and_history = ""
        for path in (plan_path, history_path):
            if path.is_file() and not path.is_symlink():
                plan_and_history += path.read_text(encoding="utf-8")
        for batch_id in sorted(set(BATCH_RE.findall(active_batch))):
            if batch_id not in plan_and_history:
                errors.append(
                    f"active batch has no matching plan or history entry: {batch_id}"
                )

    blocked_path = state_root / "BLOCKED_ITEMS.md"
    blocked_count = 0
    if blocked_path.is_file() and not blocked_path.is_symlink():
        rows = markdown_table_rows(blocked_path.read_text(encoding="utf-8"))
        for cells in rows:
            if cells and cells[0] == "ID":
                continue
            blocked_count += 1
            if len(cells) < 7:
                errors.append("BLOCKED_ITEMS.md has a malformed data row")
                continue
            item_id = cells[0] or f"row {blocked_count}"
            if cells[4].strip().lower() in EMPTY_TABLE_VALUES:
                errors.append(f"blocked item {item_id} lacks an unlock condition")
            if cells[6].strip().lower() in EMPTY_TABLE_VALUES:
                errors.append(f"blocked item {item_id} lacks a next review")

    recorded_blocked_count = progress_numbers.get("Active blockers")
    if recorded_blocked_count is not None and recorded_blocked_count != blocked_count:
        errors.append(
            "active blocker count mismatch: "
            f"PROGRESS.md={recorded_blocked_count}, rows={blocked_count}"
        )
    if current_text and blocked_count:
        current_blockers = (field_value(current_text, "Active blockers") or "").strip().lower()
        if current_blockers in EMPTY_TABLE_VALUES or current_blockers == "0":
            errors.append(
                f"CURRENT_STATE.md reports no blockers but {blocked_count} blocked row(s) exist"
            )

    if current_text:
        recorded_count = current_numbers.get("Total findings")
        if recorded_count is not None and recorded_count != len(finding_names):
            errors.append(
                "finding count mismatch: "
                f"CURRENT_STATE.md={recorded_count}, files={len(finding_names)}"
            )
        recorded_high_count = current_numbers.get("Open critical/high findings")
        if recorded_high_count is not None and recorded_high_count != high_open_count:
            errors.append(
                "open critical/high count mismatch: "
                f"CURRENT_STATE.md={recorded_high_count}, findings={high_open_count}"
            )

    return state_root, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", nargs="?", default=".", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    state_root, errors, warnings = validate(args.project_root)
    if args.json:
        print(
            json.dumps(
                {
                    "state_root": str(state_root),
                    "valid": not errors,
                    "errors": errors,
                    "warnings": warnings,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"State root: {state_root}")
        for warning in warnings:
            print(f"warning: {warning}")
        for error in errors:
            print(f"error: {error}")
        if not errors:
            print("Validation passed.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
