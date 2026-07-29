# Persistent State Contract

Use `.testing-loop/` as the single source of durable campaign state. Preserve existing content and
repair incrementally. Never recreate the directory to "start clean" unless the user explicitly
requests archival and reset.

## Contents

- [Directory layout](#directory-layout)
- [File responsibilities](#file-responsibilities)
- [Current-state schema](#current-state-schema)
- [Coverage schema](#coverage-schema)
- [Batch-history schema](#batch-history-schema)
- [Finding record](#finding-record)
- [Evidence naming](#evidence-naming)
- [Update order and invariants](#update-order-and-invariants)

## Directory layout

```text
.testing-loop/
├── TEST_PLAN.md
├── PROGRESS.md
├── CURRENT_STATE.md
├── COVERAGE.md
├── FINDINGS.md
├── TEST_HISTORY.md
├── REGRESSION_QUEUE.md
├── BLOCKED_ITEMS.md
├── screenshots/
├── evidence/
└── findings/
```

## File responsibilities

- `TEST_PLAN.md`: objective, scope, authorization, environment, test map, risks, oracles, cleanup
  limits, and current round strategy.
- `PROGRESS.md`: cumulative counts, round summaries, milestones, and trend notes.
- `CURRENT_STATE.md`: short authoritative recovery pointer. Do not turn it into a history log.
- `COVERAGE.md`: module-by-dimension coverage with confidence, latest evidence, last execution, and
  the most important gap.
- `FINDINGS.md`: index of finding records. Keep the detailed narrative in `findings/`.
- `TEST_HISTORY.md`: append-only batch ledger containing version, environment, inputs, result, and
  evidence.
- `REGRESSION_QUEUE.md`: findings or critical behaviors that need another check, including trigger,
  priority, due condition, and last result.
- `BLOCKED_ITEMS.md`: blocked tests with cause, recovery attempts, unlock condition, owner, and
  next review.
- `findings/`: one Markdown record per independent issue.
- `screenshots/`: screenshots and sequential visual evidence.
- `evidence/`: logs, traces, sanitized request/response captures, recordings, data snapshots, and
  performance observations.

## Current-state schema

Keep each field present and concrete:

```markdown
# Current State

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
- Environment: local
- Code version: unknown
- Next action: map the application and select the first batch
- Resume command or entry point: none
- Updated at: 2026-01-01T00:00:00+00:00
```

Update it after each batch, module switch, crash, environment or version change, and before every
execution boundary. The `Next action` must be executable, not "continue testing."

## Coverage schema

Use one row per module or coherent surface:

```markdown
| Module | Happy path | Input boundary | Failure recovery | State consistency | Combination/concurrency | Authorization/isolation | Stability/resources | Confidence | Last tested | Evidence and next gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
```

Use `none`, `sampled`, `substantial`, or `strong` for each dimension. Coverage is evidence-backed
confidence, not a percentage of imagined possibilities. A dimension without a linked case or
artifact cannot be `strong`.

## Batch-history schema

Append one row for each completed or blocked batch:

```markdown
| Time | Round | Batch | Module | Version/environment | Strategy | Result | Finding IDs | Evidence | Cleanup |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
```

Do not overwrite old rows when code or expectations change. Append a new result.

## Finding record

Name records `.testing-loop/findings/FINDING-NNNN.md`, using stable zero-padded IDs.

```markdown
# FINDING-NNNN: Concise observed failure

- Status: Candidate
- Discovered at:
- Module:
- Severity:
- Type:
- Environment:
- Code version:
- Account or role:
- Reproduction rate:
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
```

Use lifecycle states `Candidate`, `Open`, `Reproduced`, `Intermittent`, `Blocked`, `Fixed pending
regression`, `Regression passed`, `Closed`, or `Not a product defect`. Record every transition in
`History`.

## Evidence naming

Prefer stable names that sort and remain attributable:

```text
FINDING-0007-20260101T143012+0800-console.txt
FINDING-0007-20260101T143044+0800-request.json
BATCH-0012-20260101T143100+0800-before.png
BATCH-0012-20260101T143118+0800-after.png
```

Use relative links from findings and history. Store large or raw artifacts in `evidence/`, not
inside Markdown. Sanitize before writing.

## Update order and invariants

For a finding:

1. Save and sanitize raw evidence.
2. Create or update the finding record.
3. Update `FINDINGS.md`.
4. Update `REGRESSION_QUEUE.md` when applicable.
5. Append `TEST_HISTORY.md`.
6. Update `COVERAGE.md` and `PROGRESS.md`.
7. Update `CURRENT_STATE.md` last.

Maintain these invariants:

- Every finding file appears once in `FINDINGS.md`.
- Every referenced evidence path exists or is explicitly marked as external/unavailable.
- Counts in `PROGRESS.md` and `CURRENT_STATE.md` agree.
- The active batch in `CURRENT_STATE.md` has a matching plan or history entry.
- Blocked work has an unlock condition and next review.
- No secret, session token, cookie, personal data, or unrelated customer content is persisted.
- "Not observed" is never recorded as "does not exist."

Use local-time ISO 8601 timestamps with an explicit offset. Record the Git commit and dirty-worktree
indicator when Git is available.
