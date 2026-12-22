# Feature status record

This is a status record, **not** the canonical feature catalogue.
`docs/FEATURE_CATALOGUE.md` has not been supplied, so no feature
definitions, names or acceptance criteria are invented here. The names
below are the short scope lines given in the development brief.

Last updated: 2026-12-22.

| ID | Scope as briefed | Status | Code | Tests | Outstanding / limitations |
|---|---|---|---|---|---|
| F001 | Core architecture, interfaces and integration contract | TESTED | `odysseus/core/`, `odysseus/config.py`, `odysseus/logging_setup.py`, `odysseus/exceptions.py`, `odysseus/cli.py` | `tests/test_orchestrator.py`, `test_config.py`, `test_cli.py`, `test_integration_docs.py` | Contract not yet checked against the real Odysseus (`COMPATIBILITY_AUDIT.md`). |
| F003 | Standalone local-model module with configurable endpoints | TESTED | `odysseus/models/` | `tests/test_models.py` | Never run against a live Ollama process; simulated server only. |
| F009 | Memory: storage, retrieval, source tracking and review workflow | TESTED | `odysseus/memory/` | `tests/test_memory.py` | Retrieval is substring keyword matching. No automatic fact extraction. |
| F073 | Independent diagnostics: services, models, hardware and dependencies | TESTED | `odysseus/health/` | `tests/test_health.py` | Windows paths only simulated; not run on the target PC. |

All other IDs in F001–F134: **SPECIFICATION REQUIRED**. Their names and
dependencies are unknown, so they cannot be listed one by one.
Digital Twin / Avatar is **PARKED** (its ID is not known either).

No feature is marked VERIFIED COMPLETE: there are no canonical
acceptance criteria to verify against.

## Open questions for the owner

1. `docs/FEATURE_CATALOGUE.md`: needed before any further feature.
2. Permission levels L0–L5: not defined anywhere in this repository.
3. Relative `memory.db_path` / `audit_log_path` (raised 2026-11-11):
   anchor them to the project root, or keep resolving them against the
   working directory and say so in the description?
