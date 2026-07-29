# Evidence and Triage

Use this guide when behavior is surprising, ambiguous, intermittent, or potentially severe.

## Classify before escalating

Separate:

- product behavior that conflicts with a documented or strongly established expectation;
- environment or dependency failure;
- invalid, stale, or contaminated test data;
- automation or observation error;
- requirement ambiguity;
- expected behavior that is confusing but not defective.

Do not discard ambiguous behavior. Record a candidate finding or blocked test with the evidence
needed to decide.

## Establish an oracle

Use the strongest available expectation:

1. explicit requirement, acceptance criterion, schema, or contract;
2. existing test with a clear product invariant;
3. consistent behavior across supported interfaces or roles;
4. domain invariant that cannot safely be violated;
5. prior behavior, copy, or user intuition.

Label levels 4 and 5 as inferred expectations. A mismatch against an inferred expectation needs
product clarification before being called confirmed.

## Minimum evidence for a finding

Capture:

- exact environment, version, dirty-worktree state, role, and relevant configuration;
- preconditions and test data, sanitized when necessary;
- ordered operations with timestamps;
- expected and actual behavior;
- one independent observation beyond the original symptom when possible;
- reproduction attempts and frequency;
- screenshots, logs, traces, requests, responses, or persisted-state snapshots;
- cleanup or residual side effects.

If a severe anomaly cannot be reproduced, preserve the first evidence and mark it `Intermittent`;
do not downgrade it merely because a second attempt passed.

## Reproduce without contaminating

1. Preserve the original artifact before retrying.
2. Check whether the first attempt may have changed server-side state.
3. Recreate only disposable fixtures.
4. Minimize steps one variable at a time.
5. Repeat enough to estimate frequency within an explicit resource cap.
6. Try an adjacent entry point to define impact boundaries.
7. Stop reproduction if it risks production, real data, uncontrolled load, or destructive effects.

## Severity guide

- `Critical`: unauthorized broad access, irreversible major data loss, safety impact, or complete
  outage of a critical system.
- `High`: critical workflow unavailable, significant integrity or isolation failure, or widespread
  severe impact with no reasonable workaround.
- `Medium`: important behavior is wrong or unreliable, but scope is limited or a workaround exists.
- `Low`: minor functional, validation, interaction, accessibility, or consistency defect with small
  impact.
- `Info`: useful observation, requirement ambiguity, or improvement without demonstrated product
  failure.

Severity describes impact, not how surprising the symptom is. Keep confidence and reproduction
status separate.

## Deduplicate carefully

Treat symptoms as the same finding only when evidence supports the same failing invariant or root
mechanism. Link likely related findings rather than merging prematurely. If one fix could leave
another symptom independently broken, keep separate records.

## Regression lifecycle

When a fix or relevant change appears:

1. preserve the original reproduction case;
2. run it against the new version;
3. test nearby boundaries and alternate entry points;
4. record pass or failure with new evidence;
5. keep the finding open as `Fixed pending regression` until the required environments pass;
6. mark `Regression passed` without erasing the original failure;
7. return it to `Open` if any supported path still fails.

## Evidence hygiene

- Redact authorization headers, cookies, credentials, secrets, personal data, and unrelated records.
- Prefer the smallest relevant log window and request body.
- Record hashes or immutable artifact paths for large files when practical.
- Use original timestamps and timezone offsets.
- Do not edit a screenshot or trace in a way that could change its meaning; create a sanitized copy
  and retain only the copy when the original contains sensitive data.
- Do not commit evidence automatically. Follow repository policy and the user's sharing intent.
