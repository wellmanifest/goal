# Ticket 013: Tighten goal_read_json additionalProperties to typed JSON values

- **ID**: ticket-013
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Tighten `goal_read_json` (`proc://wellmanifest-goal/catalog/read-json/v1`) `outputSchema` in `operations/dockuri.json` so both `additionalProperties` schemas declare explicit JSON value types (`["string", "number", "boolean", "array", "object", "null"]`) instead of `description`-only objects, and remove the `description`-only bypass in `operations/test_dockuri_manifest.py`.

## Acceptance criteria

- [x] AC-01: Both `additionalProperties` objects in `goal_read_json` declare explicit JSON value types in `operations/dockuri.json`.
- [x] AC-02: `operations/test_dockuri_manifest.py` rejects `description`-only `additionalProperties` schemas and passes unittest + ruff.
- [x] AC-03: CoTutorial `repo-registry` reports `4/4 closed`, `GOV-PASS`, and `wellman check` reports `0` errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
