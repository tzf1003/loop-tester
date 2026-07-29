#!/usr/bin/env python3
"""Allocate a stable finding ID, create its record, and update the finding index."""

from __future__ import annotations

import argparse
import os
import re
import stat
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path


FINDING_RE = re.compile(r"^FINDING-(\d{4,})\.md$")
SEVERITIES = ("Critical", "High", "Medium", "Low", "Info")
INVALID_LOCK_GRACE_SECONDS = 1.0


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def one_line(value: str) -> str:
    return " ".join(value.split()).replace("|", r"\|")


@contextmanager
def state_lock(state_root: Path, timeout_seconds: float = 10.0):
    lock_path = state_root / ".state.lock"
    deadline = time.monotonic() + timeout_seconds
    descriptor: int | None = None
    while descriptor is None:
        try:
            descriptor = os.open(
                lock_path,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
        except FileExistsError:
            if lock_path.is_symlink():
                raise RuntimeError(f"refusing symbolic link for state lock: {lock_path}")
            if stale_lock(lock_path):
                try:
                    lock_path.unlink()
                except FileNotFoundError:
                    pass
                continue
            if time.monotonic() >= deadline:
                raise RuntimeError(
                    f"state lock remained busy for {timeout_seconds:g}s: {lock_path}"
                )
            time.sleep(0.05)

    try:
        os.write(descriptor, f"{os.getpid()} {time.time():.6f}\n".encode())
        os.close(descriptor)
        descriptor = None
        yield
    finally:
        if descriptor is not None:
            os.close(descriptor)
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def process_is_alive(process_id: int) -> bool:
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stale_lock(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    except OSError as error:
        raise RuntimeError(f"cannot inspect state lock: {path}: {error}") from error
    if not stat.S_ISREG(metadata.st_mode):
        raise RuntimeError(f"refusing non-regular state lock: {path}")

    age = max(0.0, time.time() - metadata.st_mtime)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = -1
    try:
        descriptor = os.open(path, flags)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise RuntimeError(f"refusing non-regular state lock: {path}")
        with os.fdopen(descriptor, "r", encoding="utf-8") as handle:
            descriptor = -1
            content = handle.read().strip().split()
    except FileNotFoundError:
        return False
    except (OSError, UnicodeError):
        return age > INVALID_LOCK_GRACE_SECONDS
    finally:
        if descriptor >= 0:
            os.close(descriptor)

    if len(content) >= 2:
        try:
            process_id = int(content[0])
            created_at = float(content[1])
        except ValueError:
            return age > INVALID_LOCK_GRACE_SECONDS
        if created_at <= 0:
            return True
    elif len(content) == 1:
        try:
            process_id = int(content[0])
        except ValueError:
            return age > INVALID_LOCK_GRACE_SECONDS
    else:
        return age > INVALID_LOCK_GRACE_SECONDS

    if process_id <= 0:
        return True
    return not process_is_alive(process_id)


@contextmanager
def open_append_regular(path: Path):
    if path.is_symlink():
        raise RuntimeError(f"refusing symbolic link for state file: {path}")
    flags = os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    descriptor = -1
    try:
        descriptor = os.open(path, flags)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise RuntimeError(f"expected regular state file: {path}")
        with os.fdopen(descriptor, "a", encoding="utf-8", newline="\n") as handle:
            descriptor = -1
            yield handle
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def next_number(findings_root: Path) -> int:
    numbers: list[int] = []
    for path in findings_root.iterdir():
        match = FINDING_RE.match(path.name)
        if not match:
            continue
        if path.is_symlink():
            raise RuntimeError(f"refusing symbolic link for finding: {path}")
        if path.is_file():
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def render(
    finding_id: str,
    title: str,
    module: str,
    severity: str,
    kind: str,
    environment: str,
    role: str,
    timestamp: str,
) -> str:
    return f"""# {finding_id}: {title}

- Status: Candidate
- Discovered at: {timestamp}
- Module: {module}
- Severity: {severity}
- Type: {kind}
- Environment: {environment}
- Code version: unknown
- Account or role: {role}
- Reproduction rate: not yet established
- Regression status: Not queued

## Preconditions

## Test data

## Reproduction steps

1.
2.
3.

## Expected result

## Actual result

## Impact

## Independent verification

## Requests, responses, and logs

## Screenshots and evidence

## Hypothesis

## Follow-up tests

## History

- {timestamp}: Created as Candidate.
"""


def create_finding(
    project_root: Path,
    title: str,
    module: str,
    severity: str,
    kind: str,
    environment: str,
    role: str,
) -> tuple[str, Path]:
    state_root = project_root.expanduser().resolve() / ".testing-loop"
    findings_root = state_root / "findings"
    index_path = state_root / "FINDINGS.md"

    if state_root.is_symlink():
        raise RuntimeError(f"refusing symbolic link for state root: {state_root}")
    if findings_root.is_symlink():
        raise RuntimeError(f"refusing symbolic link for findings directory: {findings_root}")
    if index_path.is_symlink():
        raise RuntimeError(f"refusing symbolic link for finding index: {index_path}")
    if not findings_root.is_dir() or not index_path.is_file():
        raise RuntimeError(
            "missing initialized state; run init_testing_loop.py for this project first"
        )

    with state_lock(state_root):
        if findings_root.is_symlink() or index_path.is_symlink():
            raise RuntimeError("state paths changed to symbolic links while acquiring the lock")
        try:
            index_context = open_append_regular(index_path)
            with index_context as index_handle:
                timestamp = now_iso()
                number = next_number(findings_root)
                while True:
                    finding_id = f"FINDING-{number:04d}"
                    finding_path = findings_root / f"{finding_id}.md"
                    try:
                        with finding_path.open(
                            "x",
                            encoding="utf-8",
                            newline="\n",
                        ) as handle:
                            handle.write(
                                render(
                                    finding_id,
                                    one_line(title),
                                    one_line(module),
                                    severity,
                                    one_line(kind),
                                    one_line(environment),
                                    one_line(role),
                                    timestamp,
                                )
                            )
                        break
                    except FileExistsError:
                        number += 1

                row = (
                    f"| [{finding_id}](findings/{finding_id}.md) | {one_line(title)} | "
                    f"{severity} | {one_line(module)} | Candidate | pending |\n"
                )
                try:
                    index_handle.write(row)
                    index_handle.flush()
                    os.fsync(index_handle.fileno())
                except OSError as error:
                    try:
                        finding_path.unlink()
                    except OSError as rollback_error:
                        raise RuntimeError(
                            f"failed to update index and could not remove orphan {finding_path}"
                        ) from rollback_error
                    raise RuntimeError(
                        f"failed to update index; removed unindexed {finding_path.name}"
                    ) from error
        except OSError as error:
            raise RuntimeError(f"cannot update finding index: {index_path}: {error}") from error
    return finding_id, finding_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", nargs="?", default=".", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--module", required=True)
    parser.add_argument("--severity", choices=SEVERITIES, default="Medium")
    parser.add_argument("--kind", default="Functional")
    parser.add_argument("--environment", default="unknown")
    parser.add_argument("--role", default="unknown")
    args = parser.parse_args()

    try:
        finding_id, finding_path = create_finding(
            args.project_root,
            args.title,
            args.module,
            args.severity,
            args.kind,
            args.environment,
            args.role,
        )
    except (RuntimeError, OSError) as error:
        parser.exit(2, f"error: {error}\n")

    print(f"Created {finding_id}: {finding_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
