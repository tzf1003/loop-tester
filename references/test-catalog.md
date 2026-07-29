# Progressive Test Catalog

Use this catalog to generate high-information batches. Select relevant combinations rather than
trying to exhaust every item mechanically.

## Contents

- [Map the observable product](#map-the-observable-product)
- [Strategy families](#strategy-families)
- [Cross-product generation](#cross-product-generation)
- [Batch design](#batch-design)
- [Dynamic selection](#dynamic-selection)
- [Round progression](#round-progression)
- [Exploratory prompts](#exploratory-prompts)

## Map the observable product

Inventory:

- startup, shutdown, health, recovery, and data reset paths;
- pages, routes, deep links, menus, dialogs, buttons, keyboard paths, and responsive states;
- roles, sessions, tenants, ownership boundaries, and resource lifecycles;
- forms, fields, uploads, downloads, imports, exports, search, filters, sorting, and pagination;
- public and internal APIs, asynchronous jobs, events, caches, storage, and external integrations;
- existing unit, integration, end-to-end, contract, and migration tests;
- logs, traces, metrics, database views, browser console, and network observability;
- recent changes, complex state machines, historical defects, and fragile dependencies.

Record unobservable surfaces as evidence gaps instead of assuming success.

## Strategy families

### Baseline and persistence

- Complete primary create, read, update, delete, and navigation paths.
- Verify confirmation messages against the actual persisted result.
- Refresh, revisit, relogin, restart, and compare list, detail, count, API, and storage views.
- Check cancellation, undo, idempotency, and duplicate prevention.

### Inputs and boundaries

- Empty, whitespace-only, leading or trailing whitespace, minimum, maximum, overlong, and duplicate
  values.
- Chinese, English, numbers, emoji, combining Unicode, right-to-left text, newlines, control-like
  characters, and punctuation.
- Invalid formats, negative values, zero, fractions, numeric extremes, precision loss, dates outside
  range, daylight-saving boundaries, and timezone changes.
- Empty, invalid, corrupt, oversized, same-name, and misleading-extension files.
- Client and server validation independently; direct requests must not bypass required invariants.

### Interaction and misuse

- Rapid clicks, double submission, repeated retries, loading-state actions, dialog reopen, and menu
  thrashing.
- Refresh, back, forward, close, reopen, and route changes during a mutation.
- Multiple tabs, windows, sessions, or devices editing the same resource.
- Unexpected action ordering, stale links, expired forms, partial completion, and abandoned flows.
- Keyboard-only, focus order, disabled-state, scroll, zoom, narrow viewport, and localization stress
  where relevant.

### Failure and recovery

- Offline, slow network, timeout, connection reset, partial response, malformed response, and retry.
- Dependency failure, server restart, worker restart, cache loss, session expiration, and clock skew.
- Partial success, response loss after commit, duplicate delivery, compensating action, and eventual
  consistency.
- Restore after crash without replaying an operation whose side effect is unknown.

### State consistency

- UI versus API versus persistence; list versus detail; count versus actual rows.
- Cache, search index, pagination, sorting, aggregation, and notification updates after mutations.
- Stale navigation state, optimistic updates, error rollback, and out-of-order responses.
- Cross-role, cross-tenant, cross-window, and cross-device visibility according to product rules.
- Delete, archive, restore, transfer, permission change, and old-link behavior.

### Authorization and isolation

Execute only within the authorized environment:

- unauthenticated access, expired session, disabled account, revoked access, and reauthentication;
- role visibility, action permission, direct endpoint enforcement, and hidden UI actions;
- user, tenant, project, organization, and resource ownership isolation;
- identifier substitution, stale authorization caches, transferred resources, and deleted users;
- write, read, export, bulk action, and administrative boundaries.

Authorization testing is not permission to attack an external target or access real user data.

### Stability and resources

- Repeated operations within an explicit cap, bounded batch creation, and rapid create/delete cycles.
- Long idle then resume, continuous navigation, repeated refresh, and service restarts.
- CPU, memory, handles, browser listeners, timers, polling, response latency, log growth, and test-data
  growth.
- Resource cleanup and recovery after the stability batch.

## Cross-product generation

Generate novel cases by combining two or three axes:

```text
feature × role × resource state
mutation × network failure point × retry behavior
two tabs × stale version × conflicting operation
input class × locale/timezone × persistence round-trip
recent change × historical finding pattern × adjacent module
bulk size × cancellation point × cleanup result
```

Avoid combinations that add no plausible new failure mechanism.

## Batch design

Keep a batch coherent and bounded:

```text
Batch ID:
Risk question:
Why now:
Module and entry point:
Role and preconditions:
Data:
Operations:
Failure or boundary injected:
Observations:
Independent oracle:
Evidence to capture:
Resource/time budget:
Cleanup:
Case stop condition:
Follow-up hypotheses:
```

Prefer three to ten closely related cases or one deep stateful scenario. End the batch when the risk
question has enough evidence, not when every imaginable input is exhausted.

## Dynamic selection

Score each candidate from 0 to 3 on:

- recent code or environment change;
- regression overdue or finding adjacency;
- low coverage or low evidence confidence;
- defect density or operational criticality;
- state/concurrency complexity;
- newly recovered blockage;
- time since last meaningful test;
- expected information gain.

Subtract 0 to 3 for recent repetition without a new variable. Prioritize the highest score that is
safe and executable. Break ties by user impact, then by the cheaper discriminating test.

After two consecutive batches with no new coverage, evidence, eliminated hypothesis, or stronger
confidence, force a strategy change: different module, role, operation ordering, observation
surface, failure point, scale, or environment state.

## Round progression

Use the following default emphasis while allowing risk to override the sequence:

1. Broad startup, navigation, and critical happy paths.
2. Input classes and boundary values.
3. Failure, interruption, and recovery.
4. Cross-module, multi-state, and concurrency combinations.
5. Authorization, role, ownership, and isolation.
6. Stability, repetition, scale, and resource behavior.
7. Finding-directed sibling paths, root-cause boundaries, and regressions.
8. Dynamic rounds based on history, change, evidence gaps, recovered blockages, and risk score.

Round 8 is not an ending. Continue incrementing the round and regenerate emphasis from state.

## Exploratory prompts

At the end of each batch, ask:

1. What unexpected order or partial state has not been tried?
2. Which other module, role, or lifecycle state shares this mechanism?
3. Could the UI look correct while the persisted data is wrong?
4. Could retry, caching, concurrency, or eventual consistency change the result?
5. Could a reported failure have committed a side effect, or a reported success have failed?
6. Does this anomaly imply a sibling defect or common root cause?
7. Which missing observation most weakens the conclusion?
8. Which next case adds genuinely new information?
