# Milestone A Log

Append-only log of scheduled-run changes.

## 2026-11-08 — F009 query wildcard escaping
- Gap: `MemoryStore.query` interpolated user text into `LIKE` patterns
  unescaped, so `%`/`_` acted as wildcards.
- Fix: `_escape_like` + `ESCAPE '\'` in `odysseus/memory/store.py`.
- Test: `test_query_treats_like_wildcards_literally` (fails without fix, verified via stash).
- Suite: full pytest passes.

## 2026-11-08 — F073 dependency diagnostics
- Gap: F073 requires dependency diagnostics; `run_diagnostics` had none
  (only python version, disk, config, memory store, model provider).
- Fix: `check_dependencies` in `odysseus/health/diagnostics.py`, wired
  into `run_diagnostics` (metadata-only, no imports, no network).
- Tests: `test_dependencies_check_ok_and_reports_missing`,
  `test_run_diagnostics_includes_dependencies` (both fail without the fix, verified via stash).
- Suite: 44 passed (baseline 42). Note: ran with python3.13; `python` on PATH is 3.11 without pytest.
- Remaining F073 gap: hardware (CPU/RAM/GPU) checks.

## 2026-11-08 — F073 hardware diagnostics
- Gap: no hardware (CPU/RAM) check in `run_diagnostics`.
- Fix: `check_hardware` in `odysseus/health/diagnostics.py` (stdlib only, injectable memory reader), wired into `run_diagnostics`.
- Tests: `test_hardware_check_thresholds_and_unknown`, `test_run_diagnostics_includes_hardware` (new; fail without the change as `check_hardware` doesn't exist).
- Suite: 46 passed (baseline 44, python3.13).
- Remaining F073 gap: GPU/VRAM, per-service checks, thresholds in config.

## 2026-11-08 — F009 retract approved memory
- Gap: an approved memory could never be withdrawn (no reversibility; only PENDING could be reviewed).
- Fix: `MemoryStore.retract` (approved -> rejected, row kept, audited) + `memory forget` CLI command; `_review` takes an `expected` status.
- Test: `test_retract_removes_approved_entry_from_query` (fails without the change, verified via stash).
- Suite: 47 passed (baseline 46, python3.12 venv).

### Decisions
- Hardware thresholds kept as function defaults rather than adding config schema fields (reversible, no config contract change).
- Windows RAM path (ctypes) written but not run in this Linux cloud run.
- Retracted entries reuse the REJECTED status rather than adding a new enum value (no schema change, reversible to change later); re-approval deliberately unsupported.

## 2026-11-08 — F003 enforce loopback-only model endpoint
- Gap: `identity.allow_external_providers=false` was not enforced; an `ollama` provider with a non-loopback `base_url` would send prompts off-machine (violates local-first principle).
- Fix: `build_provider(config, allow_external=False)` in `odysseus/models/registry.py` falls back to echo (audited as `model_provider_blocked`) for non-loopback hosts; CLI passes the identity flag.
- Test: `test_non_loopback_base_url_blocked_unless_external_allowed` (fails without the change: no such parameter/behaviour).
- Suite: 48 passed (baseline 47, python3.12 venv).

## 2026-11-08 — F073 configurable RAM thresholds
- Gap: hardware check thresholds were hardcoded function defaults, not configurable.
- Fix: `health.ram_warn_available_percent` / `ram_critical_available_percent` in `HealthConfig` + `config/default.yaml`; `run_diagnostics` passes them to `check_hardware`.
- Test: `test_run_diagnostics_uses_configured_ram_thresholds` (fails without the change: fields don't exist / defaults ignored).
- Suite: 49 passed (baseline 48, python3.12 venv).
- Remaining F073 gap: GPU/VRAM, per-service checks.
- Decision: supersedes the earlier "thresholds as function defaults" decision; defaults unchanged so behaviour is identical unless configured (reversible).

## 2026-11-08 — F073/F003 Ollama health check verifies configured model
- Gap: `OllamaProvider.health_check` reported healthy whenever the server answered `/api/tags`, even if the configured `model_name` was not installed (generate would then fail).
- Fix: health check now parses `/api/tags` and reports unhealthy (WARNING via diagnostics, echo fallback still available) when the model is absent; bare names match `:latest`; an unparseable list is treated as reachable.
- Test: `test_ollama_health_check_detects_missing_model` (fails without the change, verified via stash).
- Suite: 50 passed (baseline 49, python3.13; python3.12 venv unavailable this run).
- Remaining F073 gap: GPU/VRAM, per-service checks.

## 2026-11-08 — F009 de-duplicate review-inbox candidates
- Gap: submitting the same fact repeatedly created duplicate PENDING/APPROVED rows (inbox flooding, noted as a risk for future auto-extraction).
- Fix: `MemoryStore.submit_candidate` returns the existing PENDING/APPROVED entry when content matches (case/whitespace-insensitive), audited as `memory.duplicate_candidate`. REJECTED/retracted entries don't count, so they can be re-proposed.
- Test: `test_duplicate_candidate_is_not_stored_twice` (fails without the change, verified via stash).
- Suite: 51 passed (baseline 50, python3.12 venv).
- Decision: a duplicate submission keeps the original entry's source/confidence (no merge of provenance) — reversible; provenance merging can be added later.

## 2026-11-08 — F073/F001 validate health threshold ordering
- Gap: config accepted inverted warn/critical thresholds (e.g. disk warn 95 / critical 85), silently producing misleading health statuses.
- Fix: `model_validator` on `HealthConfig` in `odysseus/config.py`; load_config surfaces it as `ConfigError`.
- Test: `test_inverted_health_thresholds_are_rejected` (fails without the change, verified via stash).
- Suite: 52 passed (baseline 51, python3.13).
- Remaining F073 gap: GPU/VRAM, per-service checks.
- Decision: stricter validation could reject a user's existing odd config; defaults unaffected; reversible by removing the validator.

## 2026-11-08 — F009 CLI list-approved
- Gap: no way to see approved memories from the CLI, so `memory forget <id>` required knowing the id out-of-band.
- Fix: `memory list-approved` command in `odysseus/cli.py` (shows id, confidence, source, reviewer).
- Test: `test_cli_memory_list_approved_and_forget` (fails without the change: unknown subcommand).
- Suite: 53 passed (baseline 52, python3.13).

## 2026-11-08 — F009 blank query / non-positive limit
- Gap: `MemoryStore.query("")` matched every approved memory (`LIKE '%%'`) and a negative `limit` meant unlimited in SQLite.
- Fix: `query` returns `[]` for blank text or `limit <= 0`.
- Test: `test_blank_query_or_nonpositive_limit_returns_nothing` (fails without the change, verified via stash).
- Suite: 54 passed (baseline 53, python3.13).

## 2026-11-08 — F073 GPU/VRAM diagnostics
- Gap: no GPU/VRAM visibility in diagnostics (listed remaining F073 gap).
- Fix: `check_gpu` in `odysseus/health/diagnostics.py` (nvidia-smi local subprocess, injectable reader), wired into `run_diagnostics`.
- Test: `test_gpu_check_states_and_in_report` (fails without the change: no `check_gpu`).
- Suite: 55 passed (baseline 54, python3.11; no real GPU available in cloud run).
- Remaining F073 gap: per-service checks, configurable VRAM threshold.
- Decision: no GPU reported as OK (optional hardware); 5% free-VRAM warn threshold hardcoded, reversible.

## 2026-11-08 — F073 configurable VRAM threshold
- Gap: GPU free-VRAM warn threshold was hardcoded at 5%.
- Fix: `health.gpu_vram_warn_free_percent` in `HealthConfig` + `config/default.yaml`; `check_gpu(warn_free_percent=...)`, wired in `run_diagnostics`.
- Test: `test_gpu_vram_threshold_is_configurable` (fails without the change: no field/parameter).
- Suite: 56 passed (baseline 55, python3.11; 3.12 not the default interpreter here).
- Remaining F073 gap: per-service checks.
- Decision: supersedes the hardcoded-5% decision; default unchanged, reversible.

## 2026-11-09 — F073/F003 honour health.model_check_timeout_seconds
- Gap: `health.model_check_timeout_seconds` (default 3s) was configured but never used; diagnostics blocked for the provider's 10s generation timeout when Ollama was down.
- Fix: `ModelProvider.health_check(timeout_seconds=None)` (optional override; Echo/Ollama updated); `check_model_provider` / `run_diagnostics` pass the configured value. Providers whose `health_check(self)` lacks the parameter are still called the old way (compatibility).
- Tests: `test_ollama_health_check_timeout_override`, `test_run_diagnostics_passes_configured_model_check_timeout` (both fail without the change, verified via stash).
- Suite: 58 passed (baseline 56, python3.12 venv).
- Remaining F073 gap: per-service checks beyond the model provider.
- Decision: signature inspection used for backward compatibility instead of breaking the interface; reversible.

## 2026-11-09 — F073/F009 memory DB integrity in health check
- Gap: `memory_store` health check only counted rows; a corrupt SQLite file was not reported as such.
- Fix: `MemoryStore.integrity_check()` (PRAGMA quick_check, never raises) used by `check_memory_store` -> CRITICAL on failure.
- Test: `test_memory_store_check_detects_corrupt_database` (fails without the change, verified via stash).
- Suite: 59 passed (baseline 58, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F073 disk check targets the memory DB volume
- Gap: `run_diagnostics` defaulted disk-space checking to the working directory, not the volume holding the memory DB.
- Fix: default path is `memory_store.db_path.parent` (fallback `.` if missing); explicit `disk_path` unchanged.
- Test: `test_disk_check_defaults_to_memory_db_volume` (fails without the change, verified via stash).
- Suite: 60 passed (baseline 59, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: only the memory DB volume is checked by default (single path); multi-volume checks parked.

## 2026-11-09 — F009 atomic review transitions
- Gap: `_review` checked status then updated unconditionally (check-then-act race); a concurrent reviewer's decision could be overwritten.
- Fix: `UPDATE ... WHERE id = ? AND status = ?` plus rowcount check -> `ReviewInboxError` on loss.
- Test: `test_review_does_not_overwrite_concurrent_decision` (fails without the change, verified via stash).
- Suite: 61 passed (baseline 60, python3.12 venv).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F073/F003 config check surfaces blocked external Ollama
- Gap: a non-loopback `model.base_url` with external providers disallowed was silently swapped for the echo fallback; the `config` health check still said OK.
- Fix: `check_config` returns WARNING in that case (reuses `is_loopback_url`).
- Test: `test_config_check_warns_when_external_ollama_is_blocked` (fails without the change, verified via stash).
- Suite: 62 passed (baseline 61, python3.12 venv).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F009 Unicode case-insensitive retrieval
- Gap: `MemoryStore.query` used SQLite LIKE, which only folds ASCII, so "ärger" did not match "Ärger" (the duplicate check already used casefold).
- Fix: register a `fold` SQL function (`str.casefold`) and compare casefolded content/patterns.
- Test: `test_query_is_case_insensitive_for_non_ascii` (fails without the change, verified via stash).
- Suite: 63 passed (baseline 62, python3.11 venv).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F073 configurable pending-review warn threshold
- Gap: memory_store check warned at a hardcoded >100 pending review items.
- Fix: `health.pending_review_warn_count` (default 100) in `HealthConfig` + `config/default.yaml`; `check_memory_store(store, pending_warn_count)` wired in `run_diagnostics`.
- Test: `test_pending_review_warn_threshold_is_configurable` (fails without the change, verified via stash).
- Suite: 64 passed (baseline 63, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F009 retrieval ignores punctuation around query words
- Gap: `MemoryStore.query` split on whitespace only, so a query word like `pizza?` never matched stored `pizza`.
- Fix: strip surrounding punctuation from query words before matching.
- Test: `test_query_ignores_punctuation_around_words` (fails without the change, verified via stash).
- Suite: 65 passed (baseline 64, python3.11).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F009 source tracking on answers
- Gap: `InteractionResult` returned memory context text only; callers/audit could not tell which entries (or sources) informed an answer.
- Fix: `InteractionResult.memory_sources` (id, source) per context item + audit event `orchestrator.memory_used`.
- Test: assertion added to `test_respond_includes_approved_memory_as_context` (fails without the change, verified via stash).
- Suite: 65 passed (baseline 65, python3.11 venv).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F003 non-object JSON from Ollama no longer escapes fallback
- Gap: `OllamaProvider.generate` called `data.get` on the decoded body; a JSON list/string raised `AttributeError`, which the orchestrator does not catch, so no echo fallback.
- Fix: non-dict body raises `ModelProviderError` (retry loop unchanged).
- Test: `test_ollama_provider_non_object_json_raises_provider_error` (fails without the change, verified via stash).
- Suite: 66 passed (baseline 65, python3.12 system interpreter).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F001/F009 orchestrator survives memory-store failure
- Gap: a `MemoryError_` from `MemoryStore.query` propagated out of `Orchestrator.respond`, contradicting the "every module degrades, not crashes" principle.
- Fix: `respond` catches it, answers without memory context, marks the result degraded ("memory unavailable: ...", combined with any provider failure reason) and audits `orchestrator.memory_failed`.
- Test: `test_respond_degrades_when_memory_query_fails` (fails without the change, verified via stash).
- Suite: 67 passed (baseline 66, python3.11).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: only `MemoryError_` is caught (not arbitrary exceptions), so programming errors still surface; reversible.

## 2026-11-09 — F009 corrupt memory row raises typed error
- Gap: a corrupt row (bad tags JSON/status/timestamp) raised a raw `ValueError` from `_row_to_entry`, bypassing the orchestrator's `MemoryError_` degradation.
- Fix: `_row_to_entry` wraps decoding errors in `MemoryError_`.
- Test: `test_corrupt_row_raises_typed_memory_error` (fails without the change, verified via stash).
- Suite: 68 passed (baseline 67, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F073 crashed provider check keeps its stable name
- Gap: if a provider's `health_check` raised, the CRITICAL result was named `model_provider`, while the healthy/unhealthy paths use `model_provider:<name>`.
- Fix: `run_diagnostics` passes `model_provider:<name>` to `_safe_check`.
- Test: name assertion added to `test_a_failing_check_does_not_crash_the_whole_report` (fails without the change, verified via stash).
- Suite: 68 passed (baseline 68, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: a raising `health_check` stays CRITICAL (existing tested behaviour); not changed.

## 2026-11-09 — F073 memory store check detects a read-only database
- Gap: `check_memory_store` passed on a read-only DB file (integrity check only reads), so diagnostics said OK while saving memories would fail.
- Fix: WARNING "memory database is not writable" when `os.access(db_path, W_OK)` is false.
- Test: `test_memory_store_check_warns_when_db_not_writable` (fails without the change, verified via stash).
- Suite: 69 passed (baseline 68, python3.11).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: WARNING not CRITICAL (system still answers read-only); reversible. Windows ACL-based read-only is only approximated by `os.access` (untested here).

## 2026-11-09 — F073 dependency check flags unsupported major versions
- Gap: `check_dependencies` reported OK for any installed version, e.g. pydantic 1.x which the code cannot run on.
- Fix: `SUPPORTED_MAJOR_VERSIONS` (mirrors requirements.txt); mismatched major -> WARNING (missing stays CRITICAL).
- Test: `test_dependencies_check_warns_on_unsupported_major_version` (fails without the change, verified via stash).
- Suite: 70 passed (baseline 69, python3.13).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: WARNING not CRITICAL, only major version checked (no full specifier parsing, stdlib only); reversible.

## 2026-11-09 — F009 CLI `memory remember` rejects invalid input cleanly
- Gap: `memory remember --confidence 2` (or empty content/source) escaped as a raw `ValueError` traceback.
- Fix: `cmd_memory_remember` catches `ValueError`, prints `error: ...` to stderr, returns exit code 2.
- Test: `test_cli_memory_remember_rejects_invalid_input_cleanly` (fails without the change, verified via stash).
- Suite: 71 passed (baseline 70, python3.12).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F009 review decisions require a named reviewer
- Gap: `approve`/`reject`/`retract` accepted a blank reviewer, so the review audit trail could record no accountable reviewer.
- Fix: `MemoryStore._review` raises `ReviewInboxError` for an empty/whitespace reviewer before touching the entry.
- Test: `test_review_requires_non_blank_reviewer` (fails without the change, verified via stash).
- Suite: 72 passed (baseline 71, python3.12).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F009 reviewer name is stored trimmed
- Gap: `approve`/`reject`/`retract` stored the reviewer verbatim, so "  sam " and "sam" were different identities in the audit trail.
- Fix: `MemoryStore._review` strips the reviewer after the blank check.
- Test: `test_review_records_trimmed_reviewer` (fails without the change, verified via stash).
- Suite: 73 passed (baseline 72, python3.11).
- Remaining F073 gap: per-service checks beyond model provider and memory store.

## 2026-11-09 — F001 config rejects unknown log_level
- Gap: `log_level: LOUD` passed config validation and then crashed CLI start-up with a raw `ValueError` from `logging.setLevel`.
- Fix: `OdysseusConfig.log_level` validator accepts DEBUG/INFO/WARNING/ERROR/CRITICAL (case-insensitive, normalised to upper case); otherwise `ConfigError`.
- Test: `test_unknown_log_level_is_rejected_and_known_is_normalised` (fails without the change, verified via stash).
- Suite: 74 passed (baseline 73, python3.12 venv).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: numeric/custom logging levels are not accepted (stdlib names only); reversible.

## 2026-11-09 — F003/F001 config rejects malformed model.base_url
- Gap: `model.base_url` accepted any string (`localhost:11434`, `ftp://x`, empty), failing only at request time inside the provider.
- Fix: `ModelProviderConfig.base_url` validator requires http(s) scheme and a host; value is trimmed.
- Test: `test_malformed_model_base_url_is_rejected` (fails without the change, verified via stash).
- Suite: 78 passed (baseline 74, python3.11).
- Remaining F073 gap: per-service checks beyond model provider and memory store.
- Decision: only http/https accepted (Ollama is HTTP); reversible.

## 2026-11-09 — F073 audit log writability check
- Gap: the audit trail (a governing principle) was never diagnosed; an unwritable log dir would silently drop audit records while `health` reported OK.
- Fix: `check_audit_log` + optional `audit_log_path` arg on `run_diagnostics`; CLI `health` passes `data/audit.log`. Missing log dir -> nearest existing parent is checked.
- Test: `test_audit_log_check_warns_when_not_writable_and_ok_otherwise` (fails without the change, verified via stash).
- Suite: 79 passed (baseline 78, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: WARNING not CRITICAL (the assistant still answers); optional arg keeps existing callers compatible; reversible.

## 2026-11-09 — F009 MemoryEntry validates tags
- Gap: `tags="food"` was silently stored as `["f","o","o","d"]`; blank/non-string tags were accepted.
- Fix: `MemoryEntry.__post_init__` rejects a bare string and blank/non-string items; lists are normalised to tuples.
- Test: `test_memory_entry_rejects_bad_tags` (fails without the change, verified via stash).
- Suite: 80 passed (baseline 79, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: strict rejection (ValueError, same as other fields) rather than coercion; reversible.

## 2026-11-09 — F073 audit log check detects wrong entry type
- Gap: `check_audit_log` reported OK when a regular file sat where the log directory should be, or a directory where the log file should be.
- Fix: OK requires the log path to be a file (if it exists) or its nearest existing ancestor to be a directory, as well as writable.
- Test: `test_audit_log_check_warns_when_path_is_wrong_kind_of_entry` (fails without the change, verified via stash).
- Suite: 81 passed (baseline 80, python3.11).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: WARNING (consistent with the existing audit_log check); reversible.

## 2026-11-10 — F009 query bounded for very long input
- Gap: `MemoryStore.query` with thousands of words raised a raw `sqlite3.OperationalError` (expression tree too large).
- Fix: terms capped at the first 50 distinct words plus the whole text (`_MAX_QUERY_TERMS`).
- Test: `test_query_with_very_long_text_does_not_crash` (fails without the change, verified via stash).
- Suite: 82 passed (baseline 81, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: cap of 50 terms is arbitrary; reversible constant.

## 2026-11-10 — F073 CLI health measures disk at the memory DB volume
- Gap: `cmd_health` passed `Path(".")` as `disk_path`, defeating the earlier fix that defaults disk checks to the memory DB's directory.
- Fix: CLI no longer passes `disk_path`.
- Test: `test_cli_health_measures_disk_at_memory_db_directory` (fails without the change, verified via stash).
- Suite: 83 passed (baseline 82, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: none beyond the above; reversible.

## 2026-11-10 — F001 explicit missing config path is an error
- Gap: `--config typo.yaml` silently fell back to defaults, so a mistyped path ran with the wrong model/memory settings.
- Fix: `load_config(path)` raises `ConfigError` when an explicitly given path is not a file; the default path stays optional. CLI reports it as `error: ...`, exit 2.
- Test: `test_explicit_missing_config_path_is_an_error` (fails without the change, verified via stash). `test_defaults_without_file` encoded the old behaviour and was changed to use an empty file (`test_defaults_with_empty_file`).
- Suite: 84 passed (baseline 83, python3.11).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: strict error for explicit paths only (changes prior documented "never raises" behaviour); reversible.

## 2026-11-10 — F009 store validates auto_approve_threshold
- Gap: only the config loader range-checked `auto_approve_threshold`; constructing `MemoryStore` directly with a negative value auto-approved every candidate, bypassing the review inbox.
- Fix: `MemoryStore.__init__` raises `ValueError` unless the threshold is None or a number (not bool) in 0..1.
- Test: `test_store_rejects_out_of_range_auto_approve_threshold` (fails without the change, verified via stash).
- Suite: 85 passed (baseline 84, python3.11).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: ValueError (same as MemoryEntry validation); reversible.

## 2026-11-10 — F009 MemoryEntry validates confidence type
- Gap: `confidence="0.5"`/`None` raised a raw `TypeError`; `True` was accepted as 1.0.
- Fix: `MemoryEntry.__post_init__` raises `ValueError` unless confidence is an int/float (not bool) in 0..1.
- Test: `test_memory_entry_rejects_non_numeric_confidence` (fails without the change, verified via stash).
- Suite: 86 passed (baseline 85, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: ValueError, consistent with other fields; reversible.

## 2026-11-10 — F009 query validates argument types
- Gap: `MemoryStore.query(None)` raised an obscure `AttributeError`, and a non-int `limit` a `TypeError` from a comparison deep inside.
- Fix: `query` raises a clear `TypeError` for non-str text or a non-int/bool limit.
- Test: `test_query_rejects_wrong_argument_types` (fails without the change, verified via stash).
- Suite: 87 passed (baseline 86, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: TypeError (programmer error, not data error); reversible.

## 2026-11-10 — F009 review decisions validate reviewer type
- Gap: `approve/reject/retract` with a non-string reviewer (e.g. an int) raised an obscure `AttributeError` from `.strip()`.
- Fix: `_review` raises `ReviewInboxError` unless reviewer is a non-blank `str`.
- Test: `test_review_rejects_non_string_reviewer` (fails without the change, verified via stash).
- Suite: 88 passed (baseline 87, python3.12/3.13 env).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: ReviewInboxError (same as blank reviewer); reversible.

## 2026-11-10 — F009 MemoryEntry validates content/source type
- Gap: `MemoryEntry(content=None|5, ...)` or non-string source raised an obscure `AttributeError` from `.strip()`.
- Fix: `__post_init__` raises `ValueError` unless both are `str`.
- Test: `test_memory_entry_rejects_non_string_content_and_source` (fails without the change, verified via stash).
- Suite: 89 passed (baseline 88, python3.12).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: ValueError, consistent with other field checks; reversible.

## 2026-11-10 — F003 ollama config rejects blank model_name
- Gap: `provider: ollama` with a blank `model_name` loaded fine and only failed at request time.
- Fix: `ModelProviderConfig` model validator raises (-> `ConfigError`) for blank model_name when provider is ollama; echo unaffected.
- Test: `test_ollama_provider_rejects_blank_model_name` (fails without the change, verified via stash).
- Suite: 90 passed (baseline 89, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: considered making a raising provider health_check a WARNING, but an existing test deliberately asserts CRITICAL; left unchanged.

## 2026-11-10 — F003 base_url rejects embedded credentials
- Gap: `model.base_url: http://user:pass@host` loaded fine; the URL is echoed in diagnostics/audit output, so credentials would leak and live in the config file.
- Fix: `ModelProviderConfig` base_url validator raises (-> `ConfigError`) when the URL has a username or password.
- Test: `test_model_base_url_rejects_embedded_credentials` (fails without the change, verified via stash).
- Suite: 91 passed (baseline 90, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: reject rather than strip/redact (never silently alter credentials); reversible.

## 2026-11-10 — F073 crashed-check detail names the exception type
- Gap: a check that raised (e.g. `KeyError('x')`) was reported as `check raised: 'x'`, with no hint of the error type.
- Fix: `_safe_check` detail is now `check raised <ExceptionType>: <message>`.
- Test: `test_safe_check_failure_detail_names_exception_type` (fails without the change, verified via stash).
- Suite: 92 passed (baseline 91, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: wording change only; existing tests assert on message substrings and still pass; reversible.

## 2026-11-10 — F073 empty health report is not "OK"
- Gap: `HealthReport` with zero checks reported `overall_status` OK, claiming health with no evidence.
- Fix: empty report -> WARNING.
- Test: `test_empty_report_is_not_reported_healthy` (fails without the change, verified via stash).
- Suite: 93 passed (baseline 92, python3.13; note `python` lacked deps, used `python3.13 -m pytest`).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: WARNING rather than CRITICAL (no check failed, just no evidence); reversible.

## 2026-11-10 — F009 submit_candidate validates argument type
- Gap: `submit_candidate(None)` / a non-MemoryEntry raised an obscure `AttributeError` on `.content`.
- Fix: raises a clear `TypeError` up front.
- Test: `test_submit_candidate_rejects_non_memory_entry` (fails without the change, verified via stash).
- Suite: 94 passed (baseline 93, python3.11 after `pip install -r requirements-dev.txt`).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: TypeError (programmer error), consistent with `query`; reversible.

## 2026-11-10 — F009 read paths raise typed MemoryError_
- Gap: `query/get/list_*/count_by_status` let raw `sqlite3.DatabaseError` escape on a corrupt DB, bypassing the orchestrator's `except MemoryError_` degradation (writes were already wrapped).
- Fix: shared `MemoryStore._read` helper converts `sqlite3.Error` to `MemoryError_`; used by all read methods.
- Test: `test_read_paths_raise_typed_error_on_corrupt_database` (fails without the change, verified via stash).
- Suite: 95 passed (baseline 94, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: no behaviour change on healthy DBs; reversible.

## 2026-11-10 — F073 health CLI survives a corrupt memory DB
- Gap: `odysseus.cli health` built the MemoryStore up front, so a corrupt DB aborted with `error: ...` and no report — diagnostics failed exactly when needed.
- Fix: `cmd_health` catches `MemoryError_`, still builds config/provider, and `run_diagnostics(memory_store=None, memory_store_error=...)` emits a CRITICAL `memory_store` check alongside all other checks (exit 1).
- Test: `test_cli_health_reports_corrupt_memory_db_instead_of_erroring` (fails without the change, verified via stash).
- Suite: 96 passed (baseline 95, python3.13).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: exit code 1 (CRITICAL) retained; signature change is backwards compatible (new optional kwarg); reversible.

## 2026-11-11 — F001 chat CLI no longer misreports a memory-only degradation as a provider fallback
- Gap: `InteractionResult.degraded` covers both memory failure and provider fallback, and `chat` printed `(degraded: fell back to <provider_used>; ...)` for either — so with memory unavailable but the primary model answering, it claimed a fallback that never happened.
- Fix: `InteractionResult.used_fallback` (additive, default False) set only on the provider-fallback path; the CLI prints "fell back to ..." only when it is true.
- Test: `test_used_fallback_distinguishes_provider_fallback_from_memory_degradation`, `test_cli_chat_memory_only_degradation_does_not_claim_provider_fallback` (both fail without the change, verified via stash).
- Suite: 98 passed (baseline 96, python3.12 venv — system pip is PEP 668-managed, so deps were installed into a throwaway venv outside the repo).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: added a new field rather than changing the meaning of `degraded` (keeps existing consumers working); reversible.

## 2026-11-11 — F001 `ODYSSEUS_LOG_LEVEL` env override is honoured
- Gap: `config/.env.example` documents `ODYSSEUS_LOG_LEVEL=DEBUG`, but `_apply_env_overrides` only applied `SECTION__FIELD` names, so the top-level `log_level` could not be set from the environment and the variable was silently ignored.
- Fix: single-segment env names are applied for top-level scalar fields (`_TOP_LEVEL_SCALAR_FIELDS`, currently just `log_level`); the value goes through the existing `log_level` validation. Single-segment section names (`ODYSSEUS_MODEL`) and unknown names are still ignored.
- Test: `test_env_override_top_level_log_level` (fails without the change, verified via stash), `test_env_single_segment_section_name_is_ignored` (guard; passes before and after).
- Suite: 100 passed (baseline 98, python3.12 venv outside the repo).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: explicit allow-list of top-level scalars rather than accepting any single-segment name (a stray `ODYSSEUS_MODEL=x` must not replace a whole section); an invalid value is a `ConfigError`, same as in YAML; reversible.

## 2026-11-11 — F003/F073 Ollama health check survives a null/malformed model list
- Gap: `OllamaProvider.health_check` iterated `resp.json().get("models", [])` directly, so `{"models": null}` (a server with nothing installed) or a non-list value raised `TypeError` out of a method whose contract is "without raising"; diagnostics then showed a crashed check (CRITICAL) instead of the real state.
- Fix: null is treated as an empty list ("model not installed", unhealthy); a non-list `models` is "model list unreadable" (reachable, same as unparseable JSON); entries whose `name` is not a string are skipped.
- Test: `test_ollama_health_check_handles_null_or_malformed_model_list` (fails without the change, verified via stash).
- Suite: 101 passed (baseline 100, python3.12 venv outside the repo).
- Not verified: whether a given real Ollama version actually sends `"models": null`; simulated server only, as for the rest of `OllamaProvider`.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: a non-list `models` reports reachable/"unreadable" rather than "model missing", matching the existing policy for an unparseable body (do not claim a model is missing without evidence); reversible.

## 2026-11-11 — F009 retrieval ranks by matched terms before confidence
- Gap: `MemoryStore.query` matched any entry containing any query word of 3+ letters and ordered purely by confidence; with the orchestrator's context limit of 3, high-confidence entries sharing only a common word ("the", "what") crowded the relevant entry out of the model's context.
- Fix: `ORDER BY` now starts with the count of distinct query patterns matched (same LIKE terms as the filter), then confidence, then recency. Which entries match is unchanged; only their order (and therefore which survive `limit`) changes. No API or schema change.
- Test: `test_query_ranks_entries_matching_more_terms_first` (fails without the change, verified via stash).
- Suite: 102 passed (baseline 101, python3.12 venv outside the repo).
- Not done: stop-words, term weighting, stemming, FTS5 — the keyword/substring limitation in ARCHITECTURE.md is narrowed, not closed.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: every pattern (including the whole-text one) counts 1, no extra weight for a whole-text match — the simplest rule that is easy to reason about and to replace with FTS5 later; reversible.

## 2026-11-11 — F001/F073 unusable audit log location no longer crashes every command
- Gap: `configure_logging` let `OSError` escape when `data/audit.log` could not be created or opened (reproduced: a regular file named `data` in the working directory -> `FileExistsError` traceback from `python -m odysseus.cli health`). Every CLI command failed, including `health`, whose `audit_log` check is meant to report this condition as a WARNING.
- Fix: `configure_logging` catches `OSError` from creating the directory / opening the file, attaches a stderr handler to the audit logger instead, and logs a WARNING on the `odysseus` logger that audit records are not persisted. No signature change.
- Test: `test_cli_survives_unusable_audit_log_location` (fails without the change, verified via stash).
- Suite: 103 passed (baseline 102, python3.12 venv outside the repo).
- Not verified: Windows permission/ACL failures (only the file-in-place-of-directory case is exercised; other `OSError`s take the same code path).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.

### Decisions
- Degrade to stderr (fail open) rather than refuse to run without a durable audit trail (fail closed). Reason: `check_audit_log` already classifies this state as WARNING, not CRITICAL, and the architecture rule is "every module degrades, not crashes"; diagnostics must be runnable to show the problem. Cost: in this state autonomous actions (memory writes, review decisions) proceed with audit records on stderr only. If you would rather block state-changing commands (`memory remember/approve/reject/forget`) when the audit log is not durable, say so — that is a small follow-up and this change is easily reverted.

## 2026-11-11 — F001 `chat` CLI rejects a blank prompt cleanly
- Gap: `python -m odysseus.cli chat "   "` (or `""`) ended in a `ValueError: prompt must not be empty` traceback: `Orchestrator.respond` raises `ValueError` for a blank prompt, and `main` only translates `OdysseusError`. `memory remember` already handled its own invalid input; `chat` did not.
- Fix: `cmd_chat` catches `ValueError` from `respond`, prints `error: ...` to stderr and returns exit code 2. No change to `Orchestrator` or to any interface.
- Test: `test_cli_chat_rejects_blank_prompt_cleanly` (fails without the change, verified via stash).
- Suite: 104 passed (baseline 103, python3.12 venv outside the repo).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: handled in the CLI rather than making `respond` raise an `OdysseusError` subclass — changing the exception type would be an interface change for existing callers; reversible.

## 2026-11-11 — F003 Ollama errors carry the server's explanation
- Gap: on an HTTP error from `/api/generate`, `OllamaProvider.generate` reported only the status line (`404 Client Error: Not Found for url ...`). Ollama puts the actual reason in a JSON body (`{"error": "model 'x' not found, try pulling it first"}`), which was discarded, so the `chat` degraded reason and the `orchestrator.provider_failed` audit record did not say why the local model was skipped.
- Fix: `_server_error_message` reads the `error` string from the error response (never raises; ignores a missing/non-JSON/non-object body and a blank or non-string value), collapses whitespace, caps it at 200 characters, and `generate` appends it as `(server said: ...)`. Still a `ModelProviderError`; no interface change; retry behaviour unchanged.
- Test: `test_ollama_provider_error_includes_server_explanation` (fails without the change, verified via stash), `test_ollama_provider_error_tolerates_unusable_error_body` (5 cases) and `test_ollama_provider_error_truncates_long_server_explanation` (guards).
- Suite: 111 passed (baseline 104, python3.12 venv outside the repo).
- Not verified: the error body shape against a live Ollama process — simulated server only, as for the rest of `OllamaProvider`.
- Not done: HTTP 4xx responses are still retried `max_retries` times like any other request failure, although a retry cannot fix a missing model.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.

### Decisions
- The server's text is included in the error (and therefore in the audit log and the `chat` stderr line) rather than only logged at DEBUG. Reason: it comes from the configured model server (loopback unless `allow_external_providers` is set), it is the only place the cause is stated, and it is length-capped. If you would rather keep third-party text out of the audit log, revert this one commit.

## 2026-11-11 — F003 Ollama does not retry a permanent 4xx
- Gap: recorded as "Not done" in the previous entry — `OllamaProvider.generate` retried every HTTP error `max_retries` times, including a 404 for a model that has not been pulled. The retries could not succeed, delayed the fallback to the echo provider by one full request per retry, and the message claimed `max_retries + 1` attempts whatever happened.
- Fix: `_is_permanent_client_error` (never raises) classifies a response with an integer `status_code` in 400–499, other than 408 and 429, as not worth retrying; `generate` stops after that attempt. 5xx, 408, 429, timeouts, unparseable bodies and an error with no readable status keep the previous retry behaviour. The `ModelProviderError` text now carries the number of attempts actually made. Exception types, signature and config keys unchanged.
- Test: `test_ollama_provider_does_not_retry_a_permanent_client_error` (fails without the change, verified via stash) and `test_ollama_provider_still_retries_transient_http_errors` (5 cases, guards the unchanged retry paths).
- Suite: 117 passed (baseline 111, python3.12 venv outside the repo).
- Not verified: status codes a live Ollama process actually returns — simulated server only, as for the rest of `OllamaProvider`.
- Not done: no backoff/delay between retries (there was none before either); `Retry-After` on 429 is ignored.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: 408 and 429 stay retryable and an unknown status is treated as transient — the conservative choice that changes behaviour only where a retry is known to be futile; reversible.

## 2026-11-11 — F009/F073 uncreatable memory DB directory raises the typed error
- Gap: `MemoryStore.__init__` called `db_path.parent.mkdir(...)` unguarded. With a regular file where the data directory should be (or an unwritable parent) a raw `FileExistsError`/`NotADirectoryError`/`PermissionError` escaped; `main` only translates `OdysseusError`, so every command — including `health`, which already has a CRITICAL `memory_store` path for an unopenable store — died with a traceback. The store's own docstring promises all failures are `MemoryError_`.
- Fix: the `mkdir` is wrapped; `OSError` becomes `MemoryError_("Could not create memory database directory ...")` naming the original exception type. No signature, schema or config change.
- Test: `test_store_raises_typed_error_when_db_directory_cannot_be_created` and `test_cli_reports_uncreatable_memory_db_directory` (both fail without the change, verified via stash).
- Suite: 119 passed (baseline 117, python3.12 venv outside the repo).
- Not verified: Windows permission/ACL failures (only the file-in-place-of-directory case is exercised; other `OSError`s take the same code path).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: the exception type for this failure changes from `OSError` to `MemoryError_`. Nothing in this repo caught `OSError` from the constructor and the documented contract was already `MemoryError_`, so this is treated as a bug fix rather than an interface change; reversible by reverting this commit.

## 2026-11-11 — F009 `chat` CLI shows which memories informed the answer
- Gap: source tracking stopped at the API. `Orchestrator.respond` returns `memory_sources` (entry id + source) and audits `orchestrator.memory_used`, but `cmd_chat` printed only the answer, so from the CLI there was no sign that approved memory had been injected into the prompt, and no way to find the id to `memory forget` when an answer was shaped by a wrong fact (short of reading `data/audit.log`).
- Fix: `cmd_chat` prints `(memory used: [id] source=...; ...)` to stderr when `result.memory_sources` is non-empty. CLI only; no change to `Orchestrator`, `MemoryStore`, config or any interface.
- Test: `test_cli_chat_reports_which_memories_informed_the_answer` (fails without the change, verified via stash) and `test_cli_chat_cites_no_memory_when_none_was_used` (guard: silent when no memory was used).
- Suite: 121 passed (baseline 119, python3.12 venv outside the repo).
- Not done: the cited line shows id and source only, not confidence or content; `source` is printed as stored (no escaping of control characters, same as `memory list-pending`).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.

### Decisions
- The line is always printed (no `--sources` flag) and goes to stderr. Reason: stdout — the answer — stays byte-for-byte unchanged for anything that parses it, and showing by default is the transparent choice for a privacy-first assistant. If you would rather have it opt-in or on stdout, say so; reversible by reverting this one commit.

## 2026-11-11 — F009 rejected/retracted memories can be listed
- Gap: the review workflow had no read path for its negative decisions. `reject` and `retract` keep the row (with `reviewer` and `reviewed_at`) precisely so the decision stays inspectable, but `MemoryStore` only exposed `list_pending` / `list_approved` and the CLI only `list-pending` / `list-approved`. After `memory forget 3` there was no command that showed entry 3 again, who withdrew it, or when.
- Fix: `MemoryStore.list_rejected()` (same `_list_by_status` path as the other two) and CLI `memory list-rejected`, printing id, confidence, source, reviewer, review time and content. Additive and read-only; no schema, config or existing-interface change. README command list updated.
- Test: `test_list_rejected_shows_rejected_and_retracted_with_reviewer` and `test_cli_memory_list_rejected_shows_decision_trail` (both fail without the change, verified via stash).
- Suite: 123 passed (baseline 121, python3.12 venv outside the repo).
- Not done: the listing cannot tell a rejection from a retraction (both are REJECTED; see the 2026-11-08 decision not to add an enum value) — the audit log's `previous=` field still can. No paging/limit for a large rejected set. `source`/`content` are printed as stored (no control-character escaping, same as the other list commands).
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.

## 2026-11-11 — F009 `memory show <id>` displays an entry's full record
- Gap: part of what F009 stores was write-only from the CLI. `memory remember --tags ...` persists tags and every entry has a `created_at`, but none of `list-pending` / `list-approved` / `list-rejected` prints either, and there was no single-entry view, so checking an entry's tags or when it was proposed meant opening SQLite. `MemoryStore.get` existed but had no CLI caller.
- Fix: CLI `memory show <id>` prints content, status, source, confidence, tags, created, reviewer and reviewed (UTC ISO timestamps, `-` when unset). Read-only, calls the existing `MemoryStore.get`; an unknown id prints `error: No memory entry with id=N` to stderr and exits 2 (same convention as other invalid input). No store, schema, config or existing-interface change. README command list and the `cli.py` usage docstring updated (the docstring also gains the previously missing `memory forget`).
- Test: `test_cli_memory_show_displays_full_record_including_tags` and `test_cli_memory_show_unknown_id_is_a_clean_error` (both fail without the change, verified via stash).
- Suite: 125 passed (baseline 123, python3.12 venv outside the repo).
- Not done: tags are still not searched by `MemoryStore.query` (content only) — that would change which memories are injected into prompts, so it is left as a separate, deliberate change. `content`/`source`/tags are printed as stored (no control-character escaping, same as the list commands). No `--json` output for `show`.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.
- Decision: no audit record for `show` — it is a read, and the existing list commands are not audited either; reversible.

## 2026-11-11 — F001/F073 audit log location is configurable

- Gap: the audit log path was the hardcoded literal `"data/audit.log"` in three places in `cli.py` (two `configure_logging` calls and the `health` check), relative to the working directory. It could not be moved (e.g. to another drive or next to a relocated `memory.db_path`), contradicting "configuration separated from application logic" (F001), and `health` could only ever check that one location (F073).
- Fix: new top-level config field `audit_log_path` (default `data/audit.log`, so behaviour is unchanged), overridable with `ODYSSEUS_AUDIT_LOG_PATH`; the CLI passes it to `configure_logging` and to `run_diagnostics`. Blank values are rejected with `ConfigError`. `config/default.yaml` and `config/.env.example` updated. No interface of `configure_logging`, `run_diagnostics` or `check_audit_log` changed.
- Test: `test_cli_audit_log_path_is_configurable` (trail written to the configured file, nothing at the old location, `health` reports the configured path) and `test_audit_log_path_default_file_env_and_blank` (both fail without the change, verified via stash).
- Suite: 127 passed (baseline 125, python3.12 venv outside the repo, cloud sandbox).
- Not done: relative `audit_log_path` / `memory.db_path` are still resolved against the working directory, not the project root, although the `memory.db_path` description says "project root" (recorded in ARCHITECTURE.md). Windows path handling of the new field is untested here.
- Remaining F073 gap: per-service checks beyond model provider, memory store and audit log.

### Decisions

- Left working-directory-relative resolution as is rather than anchoring relative paths to the project root: anchoring would make an existing install started from another directory switch to a different (apparently empty) memory database and audit log. That needs the user's choice; veto/decide: (a) anchor to project root, (b) keep CWD and fix the field description.
- Placed `audit_log_path` at the top level next to `log_level` (no new config section); reversible.

## 2026-11-11 — F073/F003 `health` checks the fallback provider too

- Gap: diagnostics covered only the primary model provider. `Orchestrator` always holds a second provider (`fallback_provider`, the built-in `EchoProvider` by default) that answers when the primary fails, but `run_diagnostics` took one provider and `health` never looked at the other. A report with `model_provider:ollama: warning` therefore said nothing about whether `chat` would still get an answer.
- Fix: `run_diagnostics(..., fallback_provider=None)` adds a `fallback_provider:<name>` check (new `check_fallback_provider`, reusing `check_model_provider` and the configured `health.model_check_timeout_seconds`); `cmd_health` passes `orchestrator.fallback_provider` (and a default `EchoProvider()` on the corrupt-memory path, the same default the orchestrator uses). Unhealthy fallback = WARNING while the primary is OK, CRITICAL when the primary is not OK either. Additive: the parameter is optional and keyword-compatible, no existing check name, status or config changed; the check is skipped when the fallback is the same object as the primary.
- Test: `test_fallback_provider_gets_its_own_check`, `test_unhealthy_fallback_is_warning_alone_and_critical_with_unhealthy_primary` (tests/test_health.py) and `test_cli_health_reports_the_fallback_provider` (tests/test_cli.py: text, `--json` and corrupt-DB paths). All three fail without the change (verified via stash: 3 failed, 127 passed).
- Suite: 130 passed (baseline 127, python3.12 venv outside the repo, cloud sandbox).
- Not done: the fallback is not configurable (it is always the built-in echo provider from the CLI), so in a default install the new check is always OK and the WARNING/CRITICAL branches are exercised only by test doubles. `health` output gains one line / one JSON entry — anything that asserted an exact check count would notice (nothing in this repo does).
- Remaining F073 gap: no checks for services other than model providers, memory store and audit log — Milestone A defines no other services, so this may simply be complete for now; the user's call.

### Decisions

- Both-unhealthy is CRITICAL (so `health` exits 1). Reason: with neither provider able to answer, `chat` cannot work at all, which is a different state from "optional model down, fallback fine" (WARNING). Unreachable with the built-in echo fallback; reversible by reverting this commit.
- Separate name prefix `fallback_provider:` rather than a second `model_provider:` entry: in the default config both are `echo`, and two checks with the same name would be ambiguous for anything keying on names; reversible.
- Still awaiting the user's choice from the previous entry: relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F009 retrieval ignores stop words as search terms

- Gap: listed limitation "no stop-word list". `MemoryStore.query` used every word of three or more letters as a substring term, so a question such as "What is the capital of France?" matched every approved entry containing "the" or "what". Ranking (earlier run) put the relevant entry first, but whenever fewer relevant entries existed than the orchestrator's limit of 3, the remaining slots were filled with unrelated memories, which were then injected into the model prompt and reported as `memory used`.
- Fix: a small built-in English stop-word list (`_STOP_WORDS`, `odysseus/memory/store.py`); those words are dropped from the per-word terms (case-insensitive). The whole query text is still matched as a substring, so `query("the")` and phrases containing a stop word are unchanged. No interface, schema or config change.
- Test: `test_query_ignores_stop_words_as_search_terms` (fails without the change, verified via stash: 1 failed, 130 passed). The fixture of the existing `test_query_ranks_entries_matching_more_terms_first` was changed: its three high-confidence distractors shared only the word "the" with the query and are, by design, no longer returned, so they now share the non-stop word "capital" instead. Its assertions are unchanged and it passes both with and without this change.
- Suite: 131 passed (baseline 130, python3.12 venv outside the repo, cloud sandbox).
- Not done: the list is English-only and not configurable; a query consisting only of stop words and words under three letters ("What is this about?") now returns nothing unless the whole text matches. Substring matching ("cat" matches "category"), term weighting and stemming are unchanged. Tags are still not searched.
- Remaining F073 gap: unchanged from the previous entry (no services beyond model providers, memory store and audit log are defined in Milestone A).

### Decisions

- Behaviour change to which memories reach the prompt, made without asking: fewer (unrelated) entries are injected, none that matched a topical word are lost. Reason: injecting unrelated personal facts into prompts is the less safe default. Reversible by reverting this commit; veto if the old behaviour is wanted.
- Left "will", "can", "may" and similar out of the list (also names/nouns), and kept the list hardcoded rather than adding a config key; reversible.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F009 retrieval searches tags as well as content

- Gap: noted as "not done" in three earlier entries ("Tags are still not searched"). `memory remember --tags` stored tags and `memory show` displayed them, but `MemoryStore.query` matched content only, so tagging an entry had no effect on retrieval: an entry "Peanuts must be avoided" tagged `allergy` was not found by "any allergy?" and never reached the model prompt.
- Fix: `query` matches each term against the content plus the decoded tags (new module helper `_searchable_text`, registered as the SQL function `searchable(content, tags)`, replacing the internal `fold`). Same rules as for content: case-insensitive including non-ASCII, substring, stop words ignored, approved-only. A term present in both content and a tag counts once, so ranking by distinct matched terms is unchanged. A unit-separator between the fields stops a phrase matching across the content/tag boundary. No change to the `MemoryStore` interface, schema, config or CLI.
- Test: `test_query_matches_tags_as_well_as_content` and `test_query_survives_unreadable_tags_on_a_non_matching_row` (tests/test_memory.py). Both fail without the change (verified via stash: 2 failed, 131 passed). Also run once by hand through the CLI in a scratch directory (remember with `--tags allergy`, approve, `chat "any allergy?"` printed `(memory used: [1] source=user-note)`), echo fallback only — no live model.
- Suite: 133 passed (baseline 131, python3.12 venv outside the repo, cloud sandbox).
- Not done: tag matches are not weighted above content matches; no tag-only filter ("list everything tagged X") in the store or CLI; substring matching applies to tags too ("cat" matches the tag "category"). Nothing was run against an existing real database or on Windows.
- Remaining gaps: F073 unchanged (no services beyond model providers, memory store and audit log are defined in Milestone A). F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Behaviour change to which memories reach the prompt, made without asking: approved entries are now also retrieved by their tags, so more entries can be injected than before (the opposite direction from the stop-word change). Reason: tags are entered by the user precisely to file an entry under a word, only approved entries are affected, and the orchestrator's limit of 3 still applies. Reversible by reverting this commit; veto if tags should stay display-only.
- An unreadable (non-JSON) tags value on a row is ignored for matching rather than failing every query; the row still raises `MemoryError_` when it is returned (existing behaviour). Reversible.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F009 memory listings show control characters instead of obeying them

- Gap: noted as "not done" in three earlier entries (`source`/`content` "printed as stored, no control-character escaping"). The review inbox is where a human decides what becomes permanent memory, but `memory list-pending` printed stored text raw: a candidate whose content contained a newline produced a second line that looked like another entry (`[99] (0.99, user) ...`), and terminal escape sequences (`ESC[2K`, carriage return) or a right-to-left override could erase or reorder what the reviewer saw. The same applied to `list-approved`, `list-rejected`, `show` and the `(memory used: ...)` line of `chat`.
- Fix: new `cli._printable` renders control characters (Unicode category Cc), line/paragraph separators and bidirectional-text controls as backslash escapes (`\n`, `\x1b`, `\u202e`); the five outputs above pass content, source, tags and reviewer through it. Display only — nothing in `MemoryStore`, retrieval or the model prompt changed. Standard library only (`unicodedata`).
- Test: `test_cli_memory_listings_cannot_be_spoofed_by_control_characters` (fails without the change — verified via stash: 1 failed, 134 passed) and `test_cli_memory_listings_leave_ordinary_text_untouched` (accents, CJK, emoji with modifier, Windows-style backslash path print byte-for-byte as before; this one passes with or without the change — it guards against over-escaping). Both in tests/test_cli.py.
- Suite: 135 passed (baseline 133, python3.12 venv outside the repo, cloud sandbox).
- Not done: the model's reply printed by `chat`, `health` check details and error messages are not escaped. A literal backslash is not doubled, so typed `\n` (two characters) and an escaped newline look identical. Zero-width and other format characters (ZWSP, ZWJ, ...) are left alone. Not checked on a real terminal or on Windows — only captured output was asserted.
- Remaining gaps: F073 unchanged (no services beyond model providers, memory store and audit log are defined in Milestone A). F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Escaping is applied at the CLI only, not in `MemoryStore` or `MemoryEntry` (no rejection or stripping of control characters at submission). Reason: rejecting or altering stored content is a behaviour change to what can be remembered and to existing rows; changing only the display is the reversible option. Veto if control characters should instead be refused when a candidate is submitted.
- Zero-width format characters are deliberately not escaped (they are part of ordinary Persian/Indic text and emoji sequences); only bidi controls are. Reversible by extending `_BIDI_CONTROLS`.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F001/F009 memory context limit is configurable

- Gap: how many approved memories reach the model prompt was the literal `3` in `Orchestrator.__init__`'s default; `cli._build_orchestrator` never passed anything else, so no config file or environment variable could change it ("the orchestrator's limit of 3" in several earlier entries). A user with a larger local model could not let more facts in, and there was no way to run `chat` with memory kept out of the prompt short of retracting every entry.
- Fix: `MemoryConfig.context_limit` (default 3, 0-50; a bool, a fractional number or an out-of-range value is a `ConfigError`), passed by the CLI to the existing `Orchestrator(memory_context_limit=...)` parameter. `0` means no approved memory is added to the prompt (`MemoryStore.query` already returns nothing for a limit of 0); memory stays stored and reviewable. Documented in `config/default.yaml` and `config/.env.example`. No interface or schema change; default behaviour unchanged.
- Test: `test_memory_context_limit_defaults_to_three_and_is_overridable`, `test_memory_context_limit_rejects_unusable_values` (6 cases) in tests/test_config.py; `test_cli_chat_obeys_configured_memory_context_limit`, `test_cli_chat_memory_context_limit_zero_keeps_memory_out_of_the_prompt` in tests/test_cli.py. All fail without the change (verified by stashing `odysseus/` and `config/`: 9 failed, 135 passed).
- Suite: 144 passed (baseline 135, python3.12 venv outside the repo, cloud sandbox).
- Not done: the limit counts entries, not characters/tokens. `Orchestrator` does not validate a `memory_context_limit` passed directly in code. Not run on Windows.
- Remaining gaps: F073 unchanged (no services beyond model providers, memory store and audit log are defined in Milestone A). F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Upper bound of 50 and allowing 0 ("memory off for prompts") were chosen without asking. Reason: 0 is the privacy-conservative end and the default stays 3, so nothing changes unless the value is set; 50 is an arbitrary guard against a typo flooding the prompt. Reversible by editing the `Field` bounds; veto either.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F003 loopback Ollama requests bypass environment proxies

- Gap: `OllamaProvider` used a default `requests.Session`, which applies `HTTP_PROXY` / `ALL_PROXY` from the environment to every request unless `NO_PROXY` lists the host. With a proxy variable set (common on corporate or VPN setups) and `localhost` not in `NO_PROXY`, the request to the local model server, prompt and approved-memory context included, was sent to the proxy. That contradicts the module's own "no prompt data leaves the machine through this provider" statement and CLAUDE.md's local-first rule, and it also made a running local model look unreachable. Reproduced before the fix with a recording loopback "proxy": it received the `/api/generate` POST.
- Fix: when `OllamaProvider` creates its own session and `base_url` is loopback, it sets `session.trust_env = False` (direct connection, no environment proxies). `is_loopback_url` moved from `registry.py` to the new `odysseus/models/loopback.py` to avoid a circular import; `registry.py` re-exports it, so `odysseus.health.diagnostics` and any other importer are unaffected. No interface, config or schema change.
- Test: `test_ollama_loopback_requests_bypass_environment_proxy` (two in-process loopback HTTP servers, one acting as the proxy; asserts the proxy receives nothing and `generate` / `health_check` succeed), `test_ollama_non_loopback_session_keeps_environment_proxy_settings`, `test_ollama_leaves_a_caller_supplied_session_untouched` in tests/test_models.py. The first two fail without the change (verified by stashing `odysseus/`: 2 failed, 145 passed); the third is a guard that passes either way.
- Suite: 147 passed (baseline 144, python3.12 venv outside the repo, cloud sandbox).
- Not done: a caller-supplied session is not altered. A non-loopback `base_url` keeps honouring proxy variables. Not run on Windows (there `requests` also consults the system proxy settings; `trust_env = False` skips those too, but this was not exercised). Not tested against a real proxy or a live Ollama.
- Remaining gaps: F073 unchanged. F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Non-loopback Ollama URLs keep using environment proxies. Reason: such a URL is only reachable after the user sets `identity.allow_external_providers: true`, and a remote server may legitimately need the proxy; changing that would be a behaviour change nobody asked for. Reversible in one line; veto if all Ollama traffic should be direct.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F003 loopback Ollama requests do not follow redirects

- Gap: `OllamaProvider` let `requests` follow HTTP redirects (its default, up to 30). A 307/308 response from whatever answers on the configured loopback port made the provider re-send the `/api/generate` POST, prompt and approved-memory context included, to the redirect target, which can be any host. That contradicts the module's "no prompt data leaves the machine through this provider" statement and CLAUDE.md's local-first rule, and the `identity.allow_external_providers` gate only inspects the configured `base_url`, not where a request ends up. `health_check` followed redirects too, so a server elsewhere could be reported as the healthy local one. Reproduced before the fix with two loopback servers: the redirect target received the POST body.
- Fix: when `OllamaProvider` creates its own session for a loopback `base_url`, it sets `session.max_redirects = 0` (next to the existing `trust_env = False`); `requests` then raises `TooManyRedirects` before sending anything to the target. `generate` turns that into a `ModelProviderError` that names the target and is not retried; `health_check` returns `(False, "No Ollama server at ...: the server answered with a redirect to '...', which was not followed")`. No interface, config or schema change.
- Test: `test_ollama_loopback_requests_do_not_follow_redirects` (two in-process loopback HTTP servers; asserts the target receives nothing, one attempt per call, error and health detail name the redirect) and `test_ollama_redirect_policy_applies_only_to_its_own_loopback_session` in tests/test_models.py. Both fail without the change (verified by stashing `odysseus/`: 2 failed, 147 passed).
- Suite: 149 passed (baseline 147, python3.12 venv outside the repo, cloud sandbox).
- Not done: a caller-supplied session is not altered. A non-loopback `base_url` still follows redirects. Not run on Windows. Not tested against a live Ollama (a real Ollama does not redirect these endpoints as far as I know; not verified here).
- Remaining gaps: F073 unchanged. F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Redirects are refused outright for a loopback server, including a redirect to another loopback address. Reason: simplest rule that cannot leak, and a local Ollama has no reason to redirect; the cost is that a local reverse proxy that redirects (e.g. http to https) now fails with a message naming the target, fixed by putting the final URL in `model.base_url`. Reversible in one line; veto if same-host redirects should be followed.
- Non-loopback Ollama URLs keep following redirects, same reasoning as the proxy decision above (explicit opt-in via `identity.allow_external_providers`). Note this means an allowed remote server can redirect the prompt to a third host; say if that should be restricted too.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F001/F003 chat reply and degraded reason cannot drive the terminal

- Gap: `chat` printed `result.text` (model output) and `result.degraded_reason` exactly as received. A reply containing ESC sequences could clear the screen, change the window title or, on terminals that allow OSC 52, write to the clipboard; a bare carriage return could overwrite the `Jarvis:` line already printed. The degraded reason quotes text chosen by the model server (`server said: ...`, the redirect target), which is whitespace-collapsed but not otherwise filtered, so the same applied on stderr and a newline in a custom provider's error could forge a second `(degraded: ...)` line. Listed as "Not covered: the model's reply printed by `chat`" in the memory-listing entry above.
- Fix: `cli._printable` gained `multiline=False`. `cmd_chat` prints the reply through `_printable(text, multiline=True)`: newline, tab, line/paragraph separators and bidi controls are kept, `\r\n` becomes a newline, every other control character (category Cc) is shown as a backslash escape. The degraded reason goes through the existing one-line `_printable`. Display only; no interface, config or schema change; `InteractionResult` and the audit log are untouched; the memory-listing behaviour is unchanged (existing tests still pass).
- Test: `test_cli_chat_reply_cannot_drive_the_terminal` and `test_cli_chat_degraded_reason_cannot_drive_the_terminal` in tests/test_cli.py, using a scripted provider patched in for `build_provider`. Both fail without the change (verified by stashing `odysseus/`: 2 failed). `test_cli_chat_reply_keeps_ordinary_multiline_and_right_to_left_text` is a guard that passes either way.
- Suite: 152 passed (baseline 149, python3.12 venv outside the repo, cloud sandbox).
- Not done: `health` details and `error: ...` messages are still printed as produced. A literal backslash is not doubled. Not run on Windows or looked at in a real terminal emulator; not exercised with a live model.
- Correction to my own assumption during this run: the built-in echo fallback did not have this problem (it quotes the prompt with `repr`), so no change or test was needed there.
- Remaining gaps: F073 unchanged. F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Bidi controls and Unicode line/paragraph separators are left as they are in a model reply (they are escaped in memory listings). Reason: a reply is prose, and right-to-left languages use these marks legitimately; escaping them would garble ordinary Arabic/Hebrew answers. Cost: a reply can still be displayed in an order different from its stored characters. Reversible by dropping the `multiline` exception; veto if replies should be escaped as strictly as listings.
- Stdout of `chat` changes only for replies that contain control characters other than newline/tab (and `\r\n` is printed as `\n`). A script that parsed raw control bytes out of the reply would see escapes instead; none exists in this repo.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F073 `health` report details cannot drive the terminal

- Gap: `health` (text mode) printed each check's detail exactly as produced. The `model_provider:ollama` detail quotes text chosen by whatever answers on the model port: the installed model names from `/api/tags`, the exception text for an unreachable server, a redirect target. An ESC sequence there could clear the screen or retitle the window, and a newline could add a forged `  - memory_store: ok — ...` line to the report a user reads to decide whether the system is healthy. Listed as "Not done: `health` details ... are still printed as produced" in the previous entry.
- Fix: `cmd_health` prints the summary line, each check name and each detail through the existing one-line `cli._printable`. Display only; `HealthReport`, exit codes and `health --json` are unchanged (`json.dumps` already escapes control characters). No interface, config or schema change.
- Test: `test_cli_health_details_cannot_drive_the_terminal` in tests/test_cli.py (scripted provider patched in for `build_provider`; asserts no raw ESC/CR/bidi override, exactly one `memory_store` line, and that `--json` round-trips the detail unchanged). Fails without the change (verified by stashing `odysseus/cli.py`: 1 failed). `test_cli_health_ordinary_details_print_unchanged` is a guard that passes either way.
- Suite: 154 passed (baseline 152, python3.12 venv outside the repo, cloud sandbox).
- Not done: `error: ...` messages printed by `main()` are still printed as produced (next candidate). A literal backslash is not doubled. Not run on Windows or looked at in a real terminal emulator; not exercised against a live Ollama.
- Environment note: the first `pip install -r requirements-dev.txt` into a fresh venv hung for over two minutes and was killed; a re-run completed immediately. The default `python` here is 3.11 without pytest, so the suite was run with `python3.12` in a venv.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Bidi controls are escaped in health output (one-line mode), unlike in a model reply. Reason: a report line is a status record, not prose, and a right-to-left override could reorder what a check appears to say. Cost: a data path containing right-to-left text shows `\u200f`-style escapes in the text report (`--json` is unaffected). Reversible in one line; veto if paths should print raw.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-11 — F001 CLI `error:` messages cannot drive the terminal

- Gap: `main()` and the input-error paths of `chat` / `memory remember` printed `error: {exc}` exactly as produced. An error message can quote text that is not the program's own: a path from the config file, an environment variable or `--config`, a value from a corrupt memory row. Reproduced before the change: a config whose `memory.db_path` contained ESC `[2J` and a newline followed by `error: fake` made `chat` send the raw escape sequence to the terminal and print a second line starting with `error:`. Listed as "Not done: `error: ...` messages printed by `main()`" (next candidate) in the previous entry.
- Fix: new `cli._print_error(exc)`, used at all three `error:` sites. Each line of the message goes through the existing one-line `cli._printable`; line breaks are kept (pydantic and YAML configuration errors are multi-line) and continuation lines are indented two spaces, so only the first line can begin with `error:`. Display only; no interface, config or schema change; exception messages, exit codes and the audit log are untouched.
- Test: `test_cli_error_message_cannot_drive_the_terminal` in tests/test_cli.py (hostile `ODYSSEUS_MEMORY__DB_PATH` under a file that blocks directory creation; asserts no raw ESC/CR/bidi override and exactly one line starting with `error:`). Fails without the change (verified by stashing `odysseus/cli.py`: 1 failed, 155 passed). `test_cli_multiline_config_error_stays_readable` is a guard that passes either way.
- Suite: 156 passed (baseline 154, python3.12 venv outside the repo, cloud sandbox).
- Not done: log lines that `logging` writes to stderr (e.g. the "audit log ... is not writable" WARNING, which quotes `audit_log_path`) and argparse's own usage errors are still printed as produced. A literal backslash is not doubled. Not run on Windows or looked at in a real terminal emulator.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox). Seen while reading `OllamaProvider.generate`, not acted on: a whitespace-only `response` is accepted as a usable reply (an empty one is not), and the "no usable 'response' field" error quotes the whole response body without a length cap.

### Decisions

- Multi-line error messages stay multi-line, with continuation lines indented two spaces further than before, instead of being collapsed to one line with `\n` escapes. Reason: pydantic's "Invalid configuration" report is unreadable on one line. Cost: a script that matched continuation lines of stderr by exact leading whitespace would see two extra spaces; none exists in this repo. Reversible in one line; veto if errors should be strictly one line.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F003 a blank Ollama reply is not an answer; the error no longer quotes the response body

- Gap: `OllamaProvider.generate` refused only an empty `response` string. A whitespace-only one (`" "`, `"\n"`) was returned as a live model's answer, so the orchestrator did not fall back and `chat` printed a blank line labelled as a real reply. Separately, the "no usable 'response' field" error embedded the whole JSON body (`{data!r}`). A real `/api/generate` answer also carries `context` (token ids encoding the prompt) and timing fields, and that message goes to the audit log (`orchestrator.provider_failed`) and to the terminal as the `(degraded: ...)` reason. Both were noted as "seen, not acted on" in the previous entry.
- Fix: the check is now `not text.strip()`; new `_unusable_response_note(data)` in `odysseus/models/ollama_provider.py` builds the message: what was wrong with the field (missing / not text / empty / blank) plus `done_reason` only, whitespace-normalised and capped at the existing `_MAX_SERVER_ERROR_CHARS` (200). Still a `ModelProviderError`, still not retried (unchanged). A reply with real text keeps its surrounding whitespace. No interface, config or schema change.
- Test: in tests/test_models.py, `test_ollama_provider_whitespace_only_response_is_not_an_answer` (4 cases), `test_ollama_provider_unusable_response_error_does_not_quote_the_body` (5000-item `context`, marker string, `done_reason: "load"`), `test_ollama_provider_unusable_response_error_names_what_was_wrong` (5 cases). All 10 fail without the change (verified by stashing `odysseus/models/ollama_provider.py`: 10 failed, 157 passed). `test_ollama_provider_keeps_surrounding_whitespace_of_a_real_reply` is a guard that passes either way.
- Suite: 167 passed (baseline 156, python3.12 venv outside the repo, cloud sandbox).
- Not done: a blank reply is not retried (neither was an empty one). Models that put their output only in a separate `thinking` field would be reported as an empty reply; not handled, not verified against a live server. Log lines that `logging` writes to stderr and argparse usage errors are still printed as produced (from the previous entry).
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox). The simulated bodies here follow the documented `/api/generate` shape; `done_reason: "load"` for an empty reply is from Ollama's API documentation as recalled, not observed.

### Decisions

- The error message text changed ("Ollama returned no usable reply: ..." instead of "Ollama returned no usable 'response' field: {body}"). Reason: the body can hold prompt-derived data and be very large. Cost: the raw body is no longer available for debugging from the message (the exception type and the described cause are). Nothing in this repo matches on the old text. Reversible in one line; veto if the body should stay in the message (e.g. capped instead).
- Whitespace-only replies now trigger the fallback provider. Reason: a blank line presented as a live answer hides that the model produced nothing. Reversible by restoring `not text`; veto if a blank reply should be passed through.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F073/F003 config check warns about an unknown provider with the external gate open

- Gap: `build_provider` answers any `model.provider` it does not know with the echo fallback, whatever `identity.allow_external_providers` says (its docstring says the health module is where that is surfaced). `check_config` only warned while that flag was false. With the flag true, a typo (`olama`), a different case (`Ollama`) or a backend that does not exist here (`openai`) gave `config: ok — configuration loaded and valid` while every `chat` answer came from echo. No test covered an unknown provider name in the config check at all. The existing warning text ("is not a recognised local provider") also did not say what the system does instead.
- Fix: `check_config` in `odysseus/health/diagnostics.py` warns for any name outside `odysseus.models.registry.BUILTIN_PROVIDERS`, independent of the flag, and the detail names the known values, notes case-sensitivity and says the echo fallback will be used. `BUILTIN_PROVIDERS` is a new public frozenset in the registry (the previously unused `_BUILTIN_PROVIDERS` now aliases it), so diagnostics no longer keeps its own copy of the list. No config, schema or CLI change; the loader still accepts any provider name; status stays WARNING.
- Test: in tests/test_health.py, `test_config_check_warns_for_unknown_provider_whatever_the_external_gate` (3 names x gate closed/open; also asserts `build_provider` really returns echo for each) and `test_config_check_known_providers_follow_the_registry`. All 7 fail without the change (verified by stashing `odysseus/`: 7 failed, 167 passed). Of those, the three gate-open cases fail on the status (OK instead of WARNING); the three gate-closed cases fail only on the new detail wording, and the registry test fails because `BUILTIN_PROVIDERS` did not exist.
- Suite: 174 passed (baseline 167, python3.12 venv outside the repo, cloud sandbox).
- Smoke: `python -m odysseus.cli health` with `ODYSSEUS_MODEL__PROVIDER=Ollama` and the gate open, data paths in a scratch directory outside the repo, printed the new `config: warning` line and exited 0. Nothing was written inside the repo.
- Not done: provider names are not case-folded or trimmed (`Ollama` still means echo, now with a warning). There is no way to register a custom provider through config, so the field description's "or a custom key" has nothing behind it yet. Log lines that `logging` writes to stderr and argparse usage errors are still printed as produced (from earlier entries).
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- An unknown provider with `allow_external_providers: true` is now WARNING where it used to be OK, so `health` output and `overall_status` change for such a config (exit code stays 0; only CRITICAL exits 1). Reason: the report claimed a valid configuration while no model was called. Reversible by restoring the flag condition; veto if a custom provider key is meant to be silent when the gate is open.
- Kept WARNING rather than rejecting the name at config load. Reason: the registry deliberately keeps the system usable with a bad provider value, and rejecting would turn a working (echo) setup into a start-up error. Veto if an unknown provider should be a `ConfigError`.
- Did not make provider names case-insensitive. Reason: that changes which provider is built from an existing config (`Ollama` would start making network calls to the model server), which is a behaviour change better chosen by the user. Parked.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F073/F009 `health` reports stored memory entries that cannot be read

- Gap: `check_memory_store` ran SQLite's `quick_check`, counted rows by status and checked the file was writable. A row that cannot be decoded into a `MemoryEntry` (unknown status, tags that are not JSON, bad timestamp) passes all three, so `health` printed `memory_store: ok` while `memory list-approved` failed with `Corrupt memory row` and any `chat` whose retrieval returned that row answered degraded. The typed error for such a row was added on 2026-11-09; nothing told the user it existed before they hit it. No test covered it in the health check.
- Fix: new read-only `MemoryStore.unreadable_entry_ids()` (reads every row once, returns the ids `_row_to_entry` rejects). `check_memory_store` returns WARNING with the number of such rows and the first five ids ("and N more" beyond that). Called through `getattr`, so a store object without the method is checked as before. No config, schema or CLI change; nothing is repaired, moved or deleted.
- Test: in tests/test_health.py, `test_memory_store_check_warns_about_an_unreadable_row` (3 kinds of damage; also asserts `quick_check` still says ok and the row is left in place), `test_memory_store_check_caps_the_unreadable_ids_it_names`, `test_run_diagnostics_reports_an_unreadable_memory_row`. All 5 fail without the change (verified by stashing `odysseus/`: 5 failed, 175 passed). `test_memory_store_check_accepts_a_store_without_the_unreadable_scan` is a guard that passes either way.
- Suite: 180 passed (baseline 174, python3.12 venv outside the repo, cloud sandbox).
- Smoke: `python -m odysseus.cli health` against a scratch database outside the repo with one row's status set to `archived` printed `memory_store: warning — 1 stored memory entry cannot be read (id 1): ...` and exited 0. Nothing was written inside the repo.
- Not done: there is no command to repair, quarantine or export an unreadable row; the user has to fix it in SQLite by hand. The scan reads the whole table on every `health` run (not measured on a large database). Tags stored as a JSON string instead of a list still decode, one tag per character, and are not flagged. If the database is also not writable, only the not-writable warning is shown (one result per check). Log lines that `logging` writes to stderr and argparse usage errors are still printed as produced (from earlier entries).
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- WARNING, not CRITICAL. Reason: the store still accepts new memories and answers every query that does not return the damaged row; CRITICAL would make `health` exit 1 for a setup that mostly works. Cost: `overall_status` becomes WARNING for a database that used to report OK. Reversible in one word; veto if an unreadable row should fail the health command.
- Detection only; the row is left exactly as found. Reason: deleting or rewriting a memory row is not reversible and the content may still be recoverable by hand. A repair/quarantine command is parked until asked for.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009/F073 a `tags` column that is not a JSON list is a corrupt row

- Gap: `_row_to_entry` decoded tags with `tuple(json.loads(row["tags"]))`. The store only writes a JSON list, but any other valid JSON that happens to be iterable was coerced: a stored `"work"` came back as the tags `w`, `o`, `r`, `k`, and `{"work": 1}` as `work`. `memory show` displayed those as the entry's tags, retrieval ignored them (`_searchable_text` already accepts lists only), and `health` reported `memory_store: ok`. Recorded as "not flagged" in the previous entry; the docstring of `unreadable_entry_ids` already said "tags that are not a JSON list".
- Fix: new `_decode_tags` in `odysseus/memory/store.py` refuses a decoded value that is not a list; `_row_to_entry` wraps that in the existing `MemoryError_("Corrupt memory row id=...")`. The message names the JSON type found (`str`, `dict`), not the stored value. Because `unreadable_entry_ids` goes through `_row_to_entry`, the `health` memory check now counts such a row with no change to diagnostics. No interface, config, schema or CLI change; nothing is repaired or deleted.
- Test: `test_tags_column_that_is_not_a_json_list_is_a_corrupt_row` in tests/test_memory.py, 5 cases. The string and object cases fail without the change (verified by stashing `odysseus/`: 2 failed, 183 passed). The number, null and bool cases were already refused (a `TypeError` from `tuple()`) and are guards that pass either way. The test also asserts a stored list still decodes.
- Suite: 185 passed (baseline 180, python3.12 venv outside the repo, cloud sandbox).
- Not done: no CLI smoke run this time (covered by the unit test and the existing health tests only). There is still no command to repair, quarantine or export an unreadable row. A list holding a non-string or blank tag was already refused by `MemoryEntry` and is unchanged. Log lines that `logging` writes to stderr and argparse usage errors are still printed as produced (from earlier entries).
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A row with string or object tags is now unreadable where it used to be listed with wrong tags, so one such row makes `memory list-*` for its status fail and `health` report WARNING, as for any other corrupt row. Reason: showing tags nobody stored is silent misinformation about a memory's record, and it matches how non-JSON tags are already treated. Only a hand edit or foreign tool can produce such a row; this store never writes one. Reversible by restoring the one-line decode; veto if such rows should instead be read with empty tags.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 `memory remember` says when the fact is already stored

- Gap: since 2026-11-08 `MemoryStore.submit_candidate` returns the existing PENDING/APPROVED entry when the same content is submitted again, and discards the new submission's source, confidence and tags. The CLI printed `Submitted as entry [N] with status=...` in both cases. For a fact that was already approved this read `Submitted as entry [1] with status=approved`, i.e. as if the new submission had been stored and auto-approved, and nothing told the user that the provenance they had just typed was not kept. No test covered the CLI output for a duplicate.
- Fix: new read-only `MemoryStore.find_duplicate(content)` (public wrapper around the existing `_find_live_duplicate`; `TypeError` for a non-string). `cmd_memory_remember` calls it before `Orchestrator.remember` and, when the returned entry is that existing one, prints `Already stored as entry [N] with status=... (source=..., confidence=...); not added again. The source, confidence and tags given here were not stored with it.` The shown source goes through `_printable`. Called through `getattr`, so a store without the method is reported as before. Exit code stays 0. `Orchestrator.remember`, `submit_candidate`, the schema and config are unchanged; `find_duplicate` is listed in docs/INTEGRATION.md.
- Test: `test_cli_memory_remember_says_when_the_fact_is_already_stored`, `test_cli_memory_remember_existing_source_cannot_drive_the_terminal` (tests/test_cli.py), `test_find_duplicate_reports_what_submit_candidate_would_keep` (tests/test_memory.py). All 3 fail without the change (verified by stashing `odysseus/`: 3 failed, 185 passed).
- Suite: 188 passed (baseline 185, python3.12 venv outside the repo, cloud sandbox).
- Smoke: `python -m odysseus.cli memory remember` twice with the same fact (different case/spacing, different source) against a scratch database and audit log outside the repo printed `Submitted as entry [1] with status=pending`, then the `Already stored as entry [1] ...` line, exit 0. Nothing was written inside the repo.
- Not done: provenance of a duplicate submission is still not merged into the entry (the 2026-11-08 decision stands); only the audit record `memory.duplicate_candidate` keeps the duplicate's source, not its confidence or tags. The lookup scans pending/approved rows a second time per `remember` (not measured on a large database). Two processes submitting the same new fact at the same moment can still both store it (no unique constraint; unchanged). There is still no command to repair, quarantine or export an unreadable row.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- The duplicate case keeps exit code 0 and prints on stdout. Reason: "the fact is in memory" is the outcome the user asked for, and a non-zero code would break scripts that re-run `remember`. Cost: a script that matched the text `Submitted as entry` now sees `Already stored as entry` for a duplicate. Reversible in the CLI alone; veto if a duplicate should exit non-zero or keep the old wording.
- Report only; a duplicate's source/confidence/tags are still dropped. Reason: merging provenance changes what a reviewed entry says after it was approved, which should be the user's call. Parked until asked for.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 `memory search` shows what a text retrieves

- Gap: retrieval (`MemoryStore.query`) had no direct command. The only way to see which approved memories a text recalls was `chat`, which calls the model and prints ids and sources only (`(memory used: ...)`), not the content or the order. Checking why a memory was or was not recalled, or what a tag or the stop-word list does to a query, meant sending a prompt or opening SQLite.
- Fix: new read-only CLI command `memory search "text" [--limit N]` (`cmd_memory_search` in `odysseus/cli.py`). It prints the entries `MemoryStore.query` returns, best match first, one per line as `[id] (confidence, source) content` (stored text through `_printable`), or `No approved memories match.` The default limit is `memory.context_limit`, so the output is the set a `chat` with the same text would put in the prompt; `--limit` overrides it. Blank text and `--limit` below 1 are exit code 2 with an `error:` line. With `memory.context_limit: 0` and no `--limit` it prints that chat adds no memory and suggests `--limit`, exit 0. No store, orchestrator, schema or config change; nothing is written or audited. README and docs/ARCHITECTURE.md updated.
- Test: `test_cli_memory_search_shows_ranked_approved_matches_only`, `test_cli_memory_search_limit_defaults_to_what_chat_uses`, `test_cli_memory_search_with_context_limit_zero_says_so`, `test_cli_memory_search_rejects_blank_text_and_escapes_stored_text` (tests/test_cli.py). All 4 fail without the change (verified by stashing `odysseus/`: 4 failed, 188 passed).
- Suite: 192 passed (baseline 188, python3.12 venv outside the repo, cloud sandbox).
- Smoke: `remember` + `approve` + `memory search "what about pizza?"` against a scratch database and audit log outside the repo printed `[1] (0.80, user) Sam likes pizza`, exit 0; `search umbrella` printed `No approved memories match.`; `--limit 0` gave the error line, exit 2. The scratch files were deleted; nothing was written inside the repo.
- Not done: the output does not say why an entry ranked where it did (no match count per entry). Pending and rejected entries cannot be searched (by design of `query`). The retrieval limitation is unchanged: substring matching, no stemming, English-only stop words. Not run on Windows. Carried over: two processes submitting the same new fact at the same moment can both store it; no command to repair, quarantine or export an unreadable row.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A search is not written to the audit log. Reason: it is a read the user typed, like the `list-*` and `show` commands, which are not audited either; `chat` still audits `orchestrator.memory_used`. Veto if every retrieval should leave a record.
- The default limit follows `memory.context_limit` instead of the store's own default of 20. Reason: the main use is "what would chat recall for this"; `--limit` covers the rest. Reversible in the CLI alone.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 an id or limit beyond SQLite's integer range is not a crash

- Gap: SQLite integers are 64-bit, and Python's `sqlite3` raises `OverflowError` when asked to bind a larger int. That is not a `sqlite3.Error`, so it passed straight through `MemoryStore._read` and out of the store, contrary to the documented rule that storage failures surface as `MemoryError_` / `ReviewInboxError`. Reproduced before the change: `memory show 99999999999999999999999`, `memory approve 99999999999999999999999 --reviewer x` and `memory search pizza --limit 99999999999999999999999` each ended in a traceback (`OverflowError: Python int too large to convert to SQLite INTEGER`). No test covered it.
- Fix: in `odysseus/memory/store.py`, `get` returns `None` for an int id outside the signed 64-bit range (no such row can exist), which also makes `approve` / `reject` / `retract` raise their usual `ReviewInboxError("No memory entry with id=...")` because they look the entry up first; `query` clamps `limit` to the largest SQLite integer (a larger limit means "all matches"). No CLI, schema, config or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: `test_ids_and_limits_beyond_sqlite_integer_range_do_not_raise_overflow` (tests/test_memory.py), `test_cli_memory_id_or_limit_beyond_sqlite_range_is_not_a_traceback` (tests/test_cli.py). Both fail without the change (verified by stashing `odysseus/`: 2 failed, 192 passed).
- Suite: 194 passed (baseline 192, python3.12 venv outside the repo, cloud sandbox).
- Smoke: against a scratch database and audit log outside the repo, `memory show`, `memory approve` and `memory forget` with the id above printed `error: No memory entry with id=...`, exit 2; `memory search pizza --limit 99999999999999999999999` printed the one approved entry, exit 0. The scratch files were deleted; nothing was written inside the repo.
- Not done: `get` with a non-int id (a string, a float) is unchanged and still returns `None` or whatever SQLite's comparison gives; only the out-of-range int case was reproduced and fixed. `memory.context_limit` is already capped at 50 by config, so `chat` was not affected. Not run on Windows. Carried over: two processes submitting the same new fact at the same moment can both store it; no command to repair, quarantine or export an unreadable row; `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- An out-of-range id is reported as "not found", not as a separate "invalid id" error. Reason: it is true (no such row can exist), it matches what every other unknown id already does, and it needs no new error path in callers. Reversible in `MemoryStore.get` alone; veto if such an id should be rejected with its own message.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 the same fact submitted twice at the same moment is stored once

- Gap: `MemoryStore.submit_candidate` looked for a live duplicate on one connection, closed it, then inserted on another. Two submitters of the same new fact (two CLI processes, or two threads sharing a database) could both find nothing and both insert, leaving two PENDING entries for one fact, which the de-duplication from 2026-11-08 is meant to prevent. Carried in "Not done" since the `memory remember` entry of 2026-11-12. No test covered it.
- Fix: in `odysseus/memory/store.py`, `submit_candidate` opens one connection, takes the write lock with `BEGIN IMMEDIATE`, runs the duplicate lookup on that connection and inserts only if nothing was found, then commits. `_find_live_duplicate` takes an optional connection for this; `find_duplicate` and every read path are unchanged. A second submitter waits at `BEGIN IMMEDIATE` until the first commits, then sees its row and returns it (audited `memory.duplicate_candidate` as before). No schema, config, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: `test_same_fact_submitted_concurrently_is_stored_once` (tests/test_memory.py). It holds the first submitter between its lookup and its insert while a second store on the same file submits the same fact from another thread. Fails without the change (verified by stashing `odysseus/`: 1 failed, 194 passed; two rows stored).
- Suite: 195 passed (baseline 194, python3.12 venv outside the repo, cloud sandbox).
- Not done: no CLI smoke run and no test with two real processes (the test uses two threads with separate connections, which take the same SQLite file lock). A submitter that cannot get the write lock within the connection's 5 s timeout now fails with `MemoryError_("Could not store memory candidate: database is locked")`; before, only the insert itself could hit that. The schema still has no unique constraint, so a row inserted by another tool is not prevented. The test adds about one second to the suite (it waits for the second submitter). Not run on Windows or on a network drive, where SQLite file locking is less reliable. Carried over: no command to repair, quarantine or export an unreadable row; `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Used a transaction, not a unique index on normalised content. Reason: an index needs a schema migration and would fail to build on a database that already holds duplicates, and REJECTED rows must stay re-submittable; the transaction changes no stored data. Reversible in `submit_candidate` alone; veto if a schema-level guarantee is wanted.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F001/F003 a provider that raises the wrong exception type still gets the fallback

- Gap: `Orchestrator.respond` caught only `ModelProviderError` from the primary provider. The `ModelProvider` interface asks providers to raise only that type, but nothing enforced it, so any other exception from `provider.generate` (a bug in a new or third-party backend, e.g. a `KeyError` on an unexpected reply shape) ended the interaction with a traceback instead of the fallback answer. Diagnostics already guards a crashing provider check (`model_provider:<name>`); the orchestrator did not. Reproduced before the change with a test provider raising `KeyError("choices")`. No test covered it.
- Fix: in `odysseus/core/orchestrator.py`, `respond` also catches `Exception` from the primary provider's `generate` and degrades the same way (fallback answers, `degraded=True`, `used_fallback=True`). `degraded_reason` reads `provider '<name>' raised an unexpected <Type>: <message>` (after any memory failure), and the `orchestrator.provider_failed` audit record gains `unexpected='<Type>'`. `KeyboardInterrupt` and `SystemExit` are not `Exception` and still pass through. No interface, config, CLI or schema change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: `test_respond_falls_back_when_provider_raises_an_unexpected_exception`, `test_unexpected_provider_exception_keeps_the_memory_failure_in_the_reason` (tests/test_orchestrator.py). Both fail without the change (verified by stashing `odysseus/`: 2 failed, 196 passed). `test_keyboard_interrupt_from_a_provider_is_not_swallowed` is a guard that passes with and without the change.
- Suite: 198 passed (baseline 195, python3.12 venv outside the repo, cloud sandbox).
- Not done: no CLI smoke run (the built-in providers have no known path that raises a non-`ModelProviderError`, so `chat` could not show it without a test double). A fallback provider that itself raises still ends the interaction. A provider that returns something other than a `GenerationResponse`, or blank text, is not checked by the orchestrator. The fallback block is repeated in both `except` branches rather than factored out. Not run on Windows. Carried over: no command to repair, quarantine or export an unreadable row; `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Caught `Exception` broadly instead of leaving the crash visible. Reason: the project rule is that the system stays usable when a model backend fails; the bug is not hidden, since the exception type and message are in `degraded_reason` (printed by `chat` on stderr) and in the audit log. Reversible in `Orchestrator.respond` alone; veto if a provider bug should stop the interaction with a traceback.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F001/F003 a provider that returns no usable reply still gets the fallback

- Gap: `Orchestrator.respond` trusted whatever the primary provider's `generate` returned. A provider returning `None` or another non-`GenerationResponse` value (a bug in a new or third-party backend) ended the interaction with an `AttributeError` traceback, because the reply is read after the `try` block; a `GenerationResponse` with blank text was passed on as a live model's answer (`is_live_model=True`, `degraded=False`), so `chat` would print an empty line. Listed under "Not done" in the previous entry. Reproduced before the change with a test provider. No test covered it.
- Fix: in `odysseus/core/orchestrator.py`, the new module-level `_reply_problem(response)` describes why a reply is unusable (not a `GenerationResponse`, `text` not a string, blank text) and `respond` raises `ModelProviderError` inside the existing `try` when it does, so the existing fallback branch handles it: fallback answers, `degraded=True`, `used_fallback=True`, `degraded_reason` = `provider '<name>' returned no usable reply: <problem>`, audit `orchestrator.provider_failed`. The reply is described, never quoted. No interface, config, CLI or schema change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: `test_respond_falls_back_when_provider_returns_no_usable_reply` (5 cases), `test_unusable_reply_is_audited_as_a_provider_failure_not_a_generation` (tests/test_orchestrator.py). All 6 fail without the change (verified by stashing `odysseus/`: 6 failed, 199 passed). `test_usable_reply_with_surrounding_whitespace_is_returned_unchanged` is a guard that passes with and without the change.
- Suite: 205 passed (baseline 198, python3.12 venv outside the repo, cloud sandbox).
- Not done: no CLI smoke run (no built-in provider returns such a reply, so `chat` could not show it without a test double). The fallback provider's reply is not checked, and a fallback that raises still ends the interaction. Only `text` is checked; a `GenerationResponse` with a wrong-typed `provider_name` or `is_live_model` is passed through. Not run on Windows. Carried over: no command to repair, quarantine or export an unreadable row; `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Treated a blank reply as a provider failure rather than passing it through. Reason: `OllamaProvider` already applies this rule to itself ("a blank reply is not an answer", 2026-11-12), and a labelled fallback answer with the reason on stderr is more honest than an empty line presented as a model answer. Reversible in `Orchestrator.respond` alone; veto if an empty model reply should be shown as-is.
- Raised `ModelProviderError` (ordinary failure wording) rather than the "unexpected <Type>" wording. Reason: nothing was raised by the provider, so naming an exception type would be untrue.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F001/F003 a fallback provider that fails ends with one typed error, not a traceback

- Gap: `Orchestrator.respond` called `fallback_provider.generate` unguarded and unchecked. A custom fallback that raised a non-`ModelProviderError` exception or returned a non-`GenerationResponse` value ended the interaction with a traceback; one returning blank text was shown as the answer; one raising `ModelProviderError` surfaced only its own message, losing the primary provider's failure. Listed under "Not done" in the previous two entries. Reproduced before the change with test doubles. No test covered it.
- Fix: in `odysseus/core/orchestrator.py`, the new `Orchestrator._answer_from_fallback(request, primary_failure)` replaces the two duplicated fallback calls. It applies `_reply_problem` to the fallback's reply and catches `Exception` from it; on any failure it audits `orchestrator.fallback_failed` (with `unexpected='<Type>'` for a non-`ModelProviderError`) and raises `ModelProviderError("no provider could answer: <primary failure>; fallback provider '<name>' <problem>")`, chained to the original exception. The CLI's existing `OdysseusError` handler prints that as `error: ...` with exit code 2. No interface, config, CLI or schema change. docs/ARCHITECTURE.md "Recent fixes" and the data-flow step 4 updated.
- Test: `test_failing_fallback_ends_with_one_typed_error_naming_both_failures` (4 cases), `test_failing_fallback_is_audited_and_never_recorded_as_a_generation` (tests/test_orchestrator.py). All 5 fail without the change (verified by stashing `odysseus/`: 5 failed, 206 passed). `test_keyboard_interrupt_from_a_fallback_is_not_swallowed` is a guard that passes with and without the change.
- Suite: 211 passed (baseline 205, python3.12 venv outside the repo, cloud sandbox).
- Not done: no CLI test or smoke run (the CLI always uses the built-in `EchoProvider` fallback, which has no failing path, and no config option selects another). The raised error is always plain `ModelProviderError`; a fallback's `ModelUnavailableError` subtype survives only as `__cause__`. Only `text` is checked on a reply; a wrong-typed `provider_name` or `is_live_model` is passed through. Not run on Windows. Carried over: no command to repair, quarantine or export an unreadable row; `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Raised a typed error instead of substituting a built-in `EchoProvider` as a last resort. Reason: the caller chose that fallback explicitly, and silently answering from a third provider would hide that both configured providers failed; an error that names both is the honest outcome and changes no successful path. Reversible in `Orchestrator._answer_from_fallback` alone; veto if a last-resort echo answer is preferred.
- A fallback's own `ModelProviderError` message is now wrapped in the combined message rather than propagated as-is. Reason: the primary's failure was otherwise lost. Callers catching `ModelProviderError` are unaffected; one catching `ModelUnavailableError` specifically from `respond` would no longer match (none exists in this repo).
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 a corrupt memory row can still be read with `memory show <id> --raw`

- Gap: a stored row the store refuses as corrupt (unknown status, tags that are not a JSON list, a bad timestamp) was named by `health` (2026-11-12, `unreadable_entry_ids`) but its contents could not be read through this project: `memory show <id>` printed only `error: Corrupt memory row id=N: <reason>`, and every listing that included the row failed. The stored text could be recovered only by opening the SQLite file with another tool. Carried under "Not done" ("no command to repair, quarantine or export an unreadable row") in every entry since the health change. No test covered it.
- Fix: new read-only `MemoryStore.raw_row(entry_id)` in `odysseus/memory/store.py` returns one row's column values as stored (a dict; `None` for an unknown or out-of-range id), with no decoding or validation. In `odysseus/cli.py`, `memory show <id> --raw` prints them one per line as Python literals (`NULL` for no value), passed through `_printable` so a stored value cannot forge a line or drive the terminal. `memory show <id>` on a corrupt row keeps its error and exit code 2 and adds a second stderr line pointing to `--raw` (only when the raw read works). Nothing is written or audited. No schema or config change; `get` and every existing path are unchanged. docs/ARCHITECTURE.md "Recent fixes" and README.md updated.
- Test: tests/test_cli.py `test_cli_memory_show_raw_prints_a_corrupt_row_as_stored`, `test_cli_memory_show_on_a_corrupt_row_points_to_raw`, `test_cli_memory_show_raw_cannot_forge_lines_or_drive_the_terminal`, `test_cli_memory_show_raw_unknown_id_is_a_clean_error`, `test_cli_memory_show_raw_changes_nothing`; tests/test_memory.py `test_raw_row_returns_stored_values_of_a_row_get_refuses`, `test_raw_row_unknown_or_out_of_range_id_is_none`. All 7 fail without the change (verified by stashing `odysseus/`: 7 failed, 211 passed).
- Suite: 218 passed (baseline 211, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): stored one fact, hand-edited its status to `x`, then `memory show 1` printed the error plus the `--raw` pointer and `memory show 1 --raw` printed the eight stored columns.
- Not done: this narrows the carried item to "read"; there is still no command to repair or quarantine an unreadable row, so listings and answers that would include it keep failing until the file is fixed by hand. `--raw` has no JSON output. The `health` detail does not mention `--raw` (the pointer is only on `memory show`). `raw_row` is not part of any documented store interface; the CLI looks it up with `getattr`, as it does `find_duplicate`. Not run on Windows. Carried over: `memory search` does not say why an entry ranked where it did.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Added a read-only view and did not add a repair or quarantine command. Reason: repairing means rewriting or removing stored memory, which is not reversible without a backup convention this repo does not have yet; reading is safe and lets the user re-enter the fact. Veto or direct if a repair command is wanted, and say what it may change (e.g. set status to rejected, rewrite tags to `[]`).
- `--raw` is not written to the audit log. Reason: it is a read, like `memory show` and `memory search`, which are not audited either.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 `memory search --explain` shows which search terms each memory matched

- Gap: `memory search` listed the approved memories a text retrieves, best match first, but gave no reason for the order. `MemoryStore.query` ranks by the number of distinct search terms an entry contains, then confidence, then recency; neither the terms (stop words and short words are dropped, the whole text is a term of its own) nor an entry's count could be seen through this project, so a lower-confidence memory listed above a higher-confidence one could only be explained by reading the code. Carried under "Not done" ("`memory search` does not say why an entry ranked where it did") in every entry since the search command was added. No test covered it.
- Fix: in `odysseus/memory/store.py`, the term rule that was inline in `query` moved unchanged into the module-level `_query_terms(text)` (whole text first, then the significant words in the order typed), which `query` now calls. Two read-only methods use the same helper and touch no database: `MemoryStore.search_terms(text)` and `MemoryStore.matched_terms(text, entry)` (the terms an entry's content or tags contain, same case-insensitive substring rule as `query`). In `odysseus/cli.py`, `memory search "text" --explain` prints a `Search terms (N): ...` line and, under each memory, `    matched K of N: ...`; terms go through `_printable`. Without the flag the output is byte-for-byte what it was. Nothing is stored or audited. No schema or config change; `query`'s results and order are unchanged. docs/ARCHITECTURE.md "Recent fixes" and README.md updated.
- Test: tests/test_cli.py `test_cli_memory_search_explain_names_the_terms_each_memory_matched`, `test_cli_memory_search_explain_cannot_forge_lines_or_drive_the_terminal`; tests/test_memory.py `test_search_terms_are_the_whole_text_then_its_significant_words`, `test_matched_terms_account_for_the_order_query_returns`, `test_matched_terms_agree_with_query_on_what_matches` (the last checks, over seven query texts including `100%`, `snake_case` and stop-word queries, that `query` returns an approved entry exactly when it has a matched term). All 5 fail without the change (verified by stashing `odysseus/`: 5 failed, 218 passed).
- Suite: 223 passed (baseline 218, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): stored and approved two facts, then `memory search "does Sam like pizza with olives?" --explain` printed five search terms, the two memories, and `matched 4 of 5` / `matched 3 of 5` beneath them.
- Not done: the explanation covers the entries returned, not why another entry was left out (below the limit, not approved, or no term matched). The confidence/recency tie-break is described in `--help` only, not shown per entry. `chat` has no equivalent flag. `--explain` has no JSON output. The CLI calls the two new methods directly rather than through `getattr` (it always builds a `MemoryStore` itself); they are not part of any documented store interface in docs/INTEGRATION.md. Matching in SQL (`LIKE`) and in Python (`in`) are two implementations of the same rule, held together by the agreement test, not by construction. Not run on Windows. Carried over: no command to repair or quarantine an unreadable row.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Made the explanation opt-in (`--explain`) instead of adding it to the default output. Reason: the default output is asserted line-for-line by existing tests and may be read by scripts; an extra flag changes nothing for existing use. Veto if the explanation should always be shown.
- Counted the whole text as a search term in the `K of N` figures, although the user typed fewer words. Reason: that is how `query` scores, and a figure that differed from the real score would not explain the order. The terms line lists it first so the count can be checked.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 `memory list-approved --tag` lists the approved memories filed under one tag

- Gap: tags were stored, shown per entry and matched by retrieval, but there was no way to ask for everything filed under a tag. `memory search allergy` is a substring search over content and tags together, so it also returns entries that only mention the word or carry a longer tag (`allergy-history`), and it is capped by `--limit`. Recorded as not covered ("there is no tag-only filter ... in the store or CLI") in docs/ARCHITECTURE.md since tags became searchable. No test covered it.
- Fix: `MemoryStore.list_approved` in `odysseus/memory/store.py` takes an optional keyword-only `tag`; with it, only approved entries having a tag equal to it (case-insensitive via `casefold`, surrounding whitespace ignored) are returned, oldest first. A blank tag is a `ValueError` and a non-string a `TypeError`, so a mistake cannot fall through to "list everything". In `odysseus/cli.py`, `memory list-approved --tag <tag>` uses it; no match prints `No approved memories tagged "<tag>".` (the tag goes through `_printable`), a blank `--tag` prints `error: tag must not be empty` and exits 2. Calling `list_approved()` with no argument and `memory list-approved` without the flag behave exactly as before. Read-only, not audited. No schema or config change. docs/ARCHITECTURE.md "Recent fixes" and README.md updated.
- Test: tests/test_memory.py `test_list_approved_by_tag_returns_only_entries_filed_under_that_tag`, `test_list_approved_by_tag_matches_non_ascii_tags_case_insensitively`, `test_list_approved_refuses_a_blank_or_non_string_tag`; tests/test_cli.py `test_cli_memory_list_approved_tag_lists_only_that_tag`, `test_cli_memory_list_approved_blank_tag_is_a_clean_error`, `test_cli_memory_list_approved_tag_cannot_forge_lines_or_drive_the_terminal`. All 6 fail without the change (verified by stashing `odysseus/`: 6 failed, 223 passed).
- Suite: 229 passed (baseline 223, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): stored and approved two facts tagged `Allergy food` and `category`; `memory list-approved --tag allergy` printed the first only, `--tag cat` printed `No approved memories tagged "cat".`, `--tag " "` printed the error with exit code 2, and plain `list-approved` printed both.
- Not done: one tag per call (no combination of tags). Approved entries only; `list-pending` and `list-rejected` have no `--tag`. No command lists the tags in use. The filter runs in Python over every approved row, so an unreadable approved row fails it as it fails plain `list-approved`, and it is not indexed. `tag` is not described in docs/INTEGRATION.md, which lists the store's interface only in outline. Not run on Windows. Carried over: no command to repair or quarantine an unreadable row.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Extended `list_approved` with an optional keyword-only argument instead of adding a new method. Reason: existing calls are unaffected and the listing order and decoding stay in one place. A replacement store without the keyword would fail only when `--tag` is used. Reversible; veto if a separate method is preferred.
- Whole-tag, case-insensitive match rather than substring. Reason: `memory search` already gives the substring behaviour; a filter that returned `category` for `cat` would add nothing to it.
- A blank tag is an error, not "no filter". Reason: listing everything in answer to a mistaken filter would be misleading.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 an unreadable memory row can be moved aside with `memory quarantine <id>`

- Gap: a stored row that cannot be decoded (unknown status, tags that are not a JSON list, a bad timestamp) could be reported (`health`) and read (`memory show <id> --raw`), but nothing in this project could act on it. `approve`/`reject`/`forget` fail on it, and `list-approved`, `memory search` and `chat` retrieval fail whenever they would return it, so one bad approved row could switch memory off for matching prompts until the SQLite file was edited with another tool. Carried as "no command to repair or quarantine an unreadable row" in every entry since the unreadable-row health check. No test covered it.
- Fix: `MemoryStore.quarantine(entry_id, reviewer)` in `odysseus/memory/store.py` moves such a row from `memory_entries` into a `memory_quarantine` table in the same database, in one `BEGIN IMMEDIATE` transaction, with every stored value and its stored type unchanged plus `quarantined_at` / `quarantined_by`. It raises `ReviewInboxError` for a readable entry (any status), an unknown id, or a blank reviewer, and is audited as `memory.quarantine`. `MemoryStore.list_quarantined()` returns the quarantined rows as stored (read-only; empty if the table does not exist). The table is created on first use, not in the store's opening schema. In `odysseus/cli.py`: `memory quarantine <id> [--reviewer NAME]` and `memory list-quarantined`; the raw-value printing of `memory show --raw` moved unchanged into `_print_raw_values`, which both use. No config change; no existing method changed. docs/ARCHITECTURE.md "Recent fixes", docs/MIGRATION_ASSUMPTIONS.md (state surfaces) and README.md updated.
- Test: tests/test_memory.py `test_quarantine_moves_an_unreadable_row_aside_and_memory_works_again`, `test_quarantine_keeps_the_stored_value_and_its_type` (4 cases), `test_quarantine_refuses_a_readable_entry_in_any_status`, `test_quarantine_unknown_id_or_blank_reviewer_is_a_review_error`, `test_quarantined_id_is_not_reused_and_a_second_quarantine_is_not_found`, `test_quarantine_is_audited_and_never_creates_its_table_unless_used`; tests/test_cli.py `test_cli_memory_quarantine_moves_a_corrupt_row_aside`, `test_cli_memory_quarantine_refuses_a_readable_or_unknown_entry`, `test_cli_memory_list_quarantined_cannot_forge_lines_or_drive_the_terminal`. All 12 fail without the change (verified by stashing `odysseus/`: 12 failed, 229 passed).
- Suite: 241 passed (baseline 229, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): approved two facts and spoiled the second's `created_at`; `memory list-approved` failed and `health` warned about id 2; `memory quarantine 1` was refused as readable (exit 2); `memory quarantine 2` succeeded; `list-approved` then printed entry 1, `list-quarantined` printed entry 2's stored values, `health` reported `memory_store=ok`, and the audit log held one `memory.quarantine` line.
- Not done: no command puts a quarantined row back or repairs it. `health` does not mention quarantined rows and `count_by_status` does not count them. One id per call. `list-quarantined` has no JSON output. The transaction's rollback on a mid-way failure follows from SQLite's behaviour and is not tested by fault injection. The two new methods are not listed in docs/INTEGRATION.md, which names the store's interface in outline only; the CLI calls them directly. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Quarantine moves the row; it never deletes it. Reason: this run may not make a destructive choice, and the row may hold a fact the user wants back. Every stored value stays in the same database file and is shown by `memory list-quarantined`. Veto if unreadable rows should stay where they are until repaired by hand.
- Left out a "restore" command. Reason: putting an unreadable row back unchanged restores the failure, and a repair command needs rules for what a valid correction is; that is a separate change. The data needed for either is kept.
- Only an unreadable row can be quarantined. Reason: otherwise the command would be a way to remove approved memory without a recorded review decision (`reject` / `forget` exist for that).
- The `memory_quarantine` table is created on first use, not when the store opens. Reason: opening an existing database (including a read-only one) must not start changing its schema.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F073/F009 `health` reports how many memory rows are quarantined

- Gap: a row moved aside with `memory quarantine` is in no status count, and `health` said nothing about it, so stored data could sit outside memory with no sign of it unless someone ran `memory list-quarantined`. Recorded as not done ("`health` does not mention quarantined rows") in the previous entry and in docs/ARCHITECTURE.md. No test covered it.
- Fix: `MemoryStore.count_quarantined()` in `odysseus/memory/store.py` returns the number of rows in `memory_quarantine` (read-only; 0 when the table does not exist, and it never creates it). `check_memory_store` in `odysseus/health/diagnostics.py` appends `quarantined=N (see `memory list-quarantined`)` to the `memory_store` detail when N is above zero, in the OK result and in the warnings alike. The check's status does not change because of it. With nothing quarantined the detail is exactly as before. A store without `count_quarantined` is not asked (`getattr`, as for `unreadable_entry_ids`). No config, schema or CLI argument change. docs/ARCHITECTURE.md "Recent fixes" updated, and the two statements in the quarantine entry that this makes untrue were corrected.
- Test: tests/test_health.py `test_memory_store_check_mentions_quarantined_rows`, `test_count_quarantined_does_not_create_the_quarantine_table`, `test_run_diagnostics_reports_quarantined_rows_without_degrading`. All 3 fail without the change (verified by stashing `odysseus/`: 3 failed, 241 passed).
- Suite: 244 passed (baseline 241, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): stored two facts and spoiled the second's `created_at`; `health` warned about id 2; after `memory quarantine 2`, `health` printed `memory_store: ok — ... counts={'pending': 1} quarantined=1 (see `memory list-quarantined`)`, and `health --json` carried the same detail.
- Not done: `health` gives the count only, not the ids or dates. No threshold turns many quarantined rows into a warning. `count_by_status` still excludes them. `count_quarantined` is not listed in docs/INTEGRATION.md, which names the store's interface in outline only. Not run on Windows. Carried over: no command puts a quarantined row back or repairs it.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Quarantined rows are reported as information and leave the status at OK. Reason: quarantining is the remedy the project offers, and a permanent WARNING after using it would make `health` warn forever, since there is no restore or repair command yet. Veto if any quarantined row should keep `health` at WARNING.
- Added a separate `count_quarantined()` instead of adding a key to `count_by_status()`. Reason: `count_by_status` is printed in the detail and summed by callers and tests as "rows in memory"; a new key would change both.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F073 `health` warns when a dependency is older than the minimum in requirements.txt

- Gap: `check_dependencies` compared only the major version, although its tables are described as mirroring the ranges in requirements.txt. An environment with `requests` 2.20 (requirements.txt: `requests>=2.28,<3.0`) was reported `dependencies: ok`. Nothing tied the tables in `odysseus/health/diagnostics.py` to requirements.txt, so a change to one would not show in the other. No test covered either.
- Fix: in `odysseus/health/diagnostics.py`, a `MINIMUM_VERSIONS` table (pydantic 2.0, PyYAML 6.0, requests 2.28) and `_major_minor`, which reads the leading `N.N` of a version string (standard library `re`). `check_dependencies` reports a package with the right major version but below its minimum as WARNING: `older than the supported minimum: requests==2.20.1 (need >=2.28)`. A wrong major version is reported as before and is not also listed as too old; both kinds appear in one detail, separated by `; `. A version string that cannot be read as major.minor is listed and not judged. Missing packages stay CRITICAL. With supported versions installed the detail is exactly as before. No config, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_dependencies_check_warns_below_the_supported_minimum`, `test_dependencies_check_reports_a_wrong_major_and_a_too_old_minor_together`, `test_dependency_version_tables_agree_with_requirements_txt`. All 3 fail without the change (verified by stashing `odysseus/`: 3 failed, 244 passed).
- Suite: 247 passed (baseline 244, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, echo provider): `health` printed `dependencies: ok — pydantic==2.14.3, PyYAML==6.0.3, requests==2.34.2`. The warning path was exercised in tests only (installed versions replaced by monkeypatch); no old package was actually installed. The `data/` directory the smoke run created in the working tree (git-ignored) was deleted afterwards.
- Not done: a pre-release of the minimum itself (`2.28.0rc1`) counts as meeting it. Only the three direct dependencies are checked, not what they depend on. The minimums are a table kept in step with requirements.txt by a test, not read from it at run time (requirements.txt is not installed with the package). pyproject.toml repeats the same ranges and is not covered by the test. Not run on Windows. Carried over: no command puts a quarantined row back or repairs it.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A too-old dependency is a WARNING, not CRITICAL. Reason: same level as a wrong major version; the package is present and may work, and `health` exits non-zero only on CRITICAL. Veto if an unmet minimum should fail `health`.
- Kept the minimums as a table checked against requirements.txt by a test instead of parsing the file inside `health`. Reason: the file is not part of an installed package, and a diagnostic that depends on finding it would fail in exactly the installs it should describe.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F001/F073 `health` warns about a config name that matches no setting

- Gap: a misspelt key in the config file or in an environment override was ignored without any sign. With `model: {provder: ollama, timeout_second: 99}` and a `memroy:` section, the defaults stayed in force and `health` printed `config: ok — configuration loaded and valid` (reproduced in this run before the change). `load_config` already refuses a mistyped config *path* for the same reason. No test covered it.
- Fix: in `odysseus/config.py`, `_unrecognised_keys` compares the keys of the YAML file and the `ODYSSEUS_SECTION__FIELD` environment names with the fields of the config models, and `load_config` stores the result on the returned object, readable as `OdysseusConfig.unrecognised_keys` (a pydantic private attribute: not a schema field, not in `config show`, empty for a config built in code). In `odysseus/health/diagnostics.py`, `check_config` reports them as a WARNING: `N configuration name(s) not recognised and ignored (check the spelling; the default applies instead): 'model.provder', ...`, alone or appended to the existing provider warnings. Names are shown with `repr`, at most 10, never values. An environment variable is reported only when its section exists and its field does not. Loading behaviour is unchanged: nothing is rejected. With no unknown names every output is exactly as before. No config key, CLI argument or interface signature changed. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_config.py `test_misspelt_keys_in_the_config_file_are_recorded`, `test_misspelt_field_in_an_environment_override_is_recorded`, `test_shipped_default_config_has_no_unrecognised_keys`, `test_config_built_in_code_has_no_unrecognised_keys`; tests/test_health.py `test_config_check_warns_about_a_misspelt_config_key`, `test_config_check_names_misspelt_keys_beside_another_warning`, `test_config_check_unrecognised_key_cannot_forge_lines_and_long_lists_are_cut`. All 7 fail without the change (verified by stashing `odysseus/`: 7 failed, 247 passed).
- Suite: 254 passed (baseline 247, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): with the three misspelt names above, `health` printed `config: warning — 3 configuration names not recognised and ignored (check the spelling; the defaults apply instead): 'model.provder', 'model.timeout_second', 'memroy'` and exited 0; with `ODYSSEUS_HEALTH__DISK_WARN=1` and the shipped config it named that variable.
- Not done: only `health` says it; `chat`, `memory` and `config show` load the same config without comment. Names passed in code through `load_config(overrides=...)` are not checked. A misspelt *section* in an environment variable (`ODYSSEUS_MODLE__PROVIDER`) is not reported, because other `ODYSSEUS_*` variables may not be this project's. The property is not listed in docs/INTEGRATION.md. Not run on Windows. Carried over: no command puts a quarantined row back or repairs it.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- An unknown config name is a WARNING in `health`, not a load error. Reason: rejecting it would stop every command for a config file that loads today (including one carrying keys for a later feature or for upstream Odysseus), which is a compatibility break this run should not make alone. Veto if unknown keys should fail loading (`extra="forbid"`).
- Environment variables with an unknown section are not reported. Reason: the `ODYSSEUS_` prefix may be shared with the original Odysseus or other tools, and warning about their variables would be permanent noise.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-12 — F009 a quarantine can be undone with `memory restore-quarantined`

- Gap: `memory quarantine` could not be reversed from this project. A row moved aside by mistake stayed in `memory_quarantine` until the SQLite file was edited with another tool. Recorded as not done ("no command puts a quarantined row back or repairs it") in every entry since the quarantine change and in docs/ARCHITECTURE.md. CLAUDE.md asks for reversible operations where feasible. No test covered it.
- Fix: `MemoryStore.restore_quarantined(entry_id, reviewer)` in `odysseus/memory/store.py` moves one row from `memory_quarantine` back into `memory_entries` under its original id, values unchanged, in one `BEGIN IMMEDIATE` transaction, and audits it (`memory.restore_quarantined`: id, reviewer, stored status, who had quarantined it). It refuses, with `ReviewInboxError`, a blank reviewer, an id that is not quarantined (also when the quarantine table does not exist, which it does not create), and an id that is in use in `memory_entries` again. CLI `memory restore-quarantined <id> [--reviewer NAME]` in `odysseus/cli.py`. The row is not repaired and its status is not changed, so an unreadable row is unreadable again and `health` warns about it again. No config or schema change; no existing method or output changed. README.md and docs/ARCHITECTURE.md "Recent fixes" updated, and the "Not covered" sentence of the quarantine entry amended.
- Test: tests/test_memory.py `test_restore_quarantined_puts_the_row_back_exactly_as_stored`, `test_restore_quarantined_keeps_the_stored_value_and_its_type` (3 cases), `test_restore_quarantined_unknown_id_or_blank_reviewer_is_a_review_error`, `test_restore_quarantined_refuses_an_id_that_is_in_use_and_keeps_both_rows`, `test_restore_quarantined_is_audited`; tests/test_cli.py `test_cli_memory_restore_quarantined_undoes_a_quarantine`, `test_cli_memory_restore_quarantined_refuses_an_entry_that_is_not_quarantined`. All 9 fail without the change (verified by stashing `odysseus/`: 9 failed, 254 passed).
- Suite: 263 passed (baseline 254, python3.12 venv outside the repo, cloud sandbox).
- Smoke run (cloud sandbox, temporary directory outside the repo, echo provider): stored two facts, spoiled the second's `created_at`, ran `memory quarantine 2` (`health`: `memory_store: ok ... quarantined=1`), then `memory restore-quarantined 2 --reviewer sam` printed `Restored [2] from quarantine (...)` and exited 0; `health` then warned `1 stored memory entry cannot be read (id 2)` with `counts={'pending': 2}`; a second restore exited 2 with `error: No quarantined entry with id=2`. The git-ignored `data/` directory that the test and smoke runs created in the working tree was deleted afterwards.
- Not done: no command repairs an unreadable or quarantined row (a restore returns it as it was). Rows are restored one id at a time. After a restore the quarantine record (when, by whom) survives only in the audit log. `restore_quarantined` is not listed in docs/INTEGRATION.md, which names the store's interface in outline only. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A restore puts the row back as stored and does not require it to be readable first. Reason: it is a plain undo; requiring a repair would need a repair command, which does not exist, and would make the undo unusable. The row was only ever quarantined because it was unreadable, so a restore cannot add anything to approved memory that was not stored as approved before. Veto if a restore should be allowed only after a repair.
- An id that is already in use is refused, not renumbered. Reason: renumbering would break the link between the row and its earlier audit entries; the store never reuses ids, so this only arises after an outside edit.
- No L0–L5 permission level is attached to the new command. Reason: the level definitions are not in this repo; it follows the existing `quarantine` command (named reviewer, audited). To be revisited when the levels are defined.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F001 integration guide lists the whole `MemoryStore` interface, kept in step by a test

- Gap: docs/INTEGRATION.md, the guide for merging into the original Odysseus, named 7 of `MemoryStore`'s 20 public methods, told an adapter author to implement "the same five methods" (an adapter built that way would break `health` and most `memory` commands), and stated "41 tests" (263 at baseline). Every entry since the quarantine change recorded a new method as "not listed in docs/INTEGRATION.md". Nothing tied the guide to the code.
- Fix: docs/INTEGRATION.md: a "`MemoryStore` methods" table with every public method, its purpose and which caller uses it (required vs optional via `getattr`), plus the `db_path` attribute `health` reads; the adapter paragraph now says `Orchestrator` alone needs `submit_candidate` and `query` and points to the table; the hard-coded test count was removed. Docs and tests only; no code, config or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_integration_docs.py `test_integration_doc_names_every_public_method` (MemoryStore, ModelProvider, Orchestrator), `test_integration_doc_memory_table_lists_only_real_methods`, `test_integration_doc_states_no_test_count`. 3 of the 5 fail without the doc change (verified by stashing docs/INTEGRATION.md: 3 failed, 2 passed); the ModelProvider and Orchestrator cases already passed and guard against regressions.
- Suite: 268 passed (baseline 263, python3.12 venv outside the repo, cloud sandbox).
- Not done: the required/optional labels and signatures were checked by reading the code, not by a test. `OdysseusConfig` members are not checked. docs/MIGRATION_ASSUMPTIONS.md was not re-audited in this run. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Removed the test count from the guide instead of updating it. Reason: any number there goes stale with the next change; the log already records the count for each change.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` lists a GPU that does not report its memory instead of failing the GPU query

- Gap: `_read_gpus` (the nvidia-smi reader behind the `gpu` check) had no tests: coverage showed its parsing lines never ran, and the existing GPU tests passed a fake reader. nvidia-smi prints a bracketed placeholder (`[N/A]`, `[Not Supported]`) for a memory value a device cannot give; `int("[N/A]")` raised `ValueError`, so one such GPU turned the whole result into `warning — nvidia-smi present but query failed` and hid every other GPU's figures, including a nearly full one.
- Fix: `odysseus/health/diagnostics.py`: parsing moved into `_parse_nvidia_smi(out)` and `_vram_mib(field)`. A bracketed placeholder becomes None; `check_gpu` shows such a GPU as `<name>: VRAM not reported` and does not let it change the status; other GPUs are judged as before. Any other non-numeric value, or a line that does not have three fields, still raises `ValueError` and is a failed query (WARNING). Blank lines are skipped. The reader's tuple type is now `(str, int | None, int | None)`. No config, schema or CLI change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_read_gpus_parses_nvidia_smi_output`, `test_read_gpus_without_nvidia_smi_is_no_gpu`, `test_read_gpus_unreadable_output_or_failed_run_is_a_failed_query` (3 cases), `test_gpu_that_does_not_report_memory_is_listed_not_a_failed_query`, `test_gpu_without_memory_figures_does_not_hide_a_full_gpu`; `shutil.which` and `subprocess.run` are faked, so no GPU or nvidia-smi is needed. 2 of the 7 fail without the change (verified by stashing `odysseus/`: 2 failed, 273 passed); the other 5 cover reader behaviour that already worked but was untested.
- Suite: 275 passed (baseline 268, python3.12 venv outside the repo, cloud sandbox).
- Not done: not run against a real nvidia-smi (this sandbox has no GPU); the placeholder handling follows nvidia-smi's documented bracketed form. AMD/Apple GPUs are still not detected. A failed query still does not say why. Other coverage gaps seen this run (not changed): the Windows RAM branch of `_read_memory_bytes`, the `/proc/meminfo` path without `MemAvailable`, the disk-space WARNING/CRITICAL branches, and `loopback.py` lines 17–20. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A GPU with no memory figures is reported as information, not a WARNING. Reason: nothing is wrong with it and the GPU is optional; a WARNING on every run for such a board would be permanent noise. Veto if any unreported VRAM should warn.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F003 the loopback gate refuses URLs whose host `requests` reads differently

- Gap: `is_loopback_url` (odysseus/models/loopback.py) decided "loopback" from `urllib.parse.urlparse(url).hostname`, but `requests` connects to the host urllib3's `parse_url` finds, and the two disagree when the authority holds a backslash before `@`. Reproduced before the change: `http://evil.example\@127.0.0.1:11434` gave `is_loopback_url(...) == True` while `requests.Request(...).prepare()` targeted `evil.example`. `build_provider` with such a config (built with `ModelProviderConfig.model_construct`, i.e. without validation) returned an `OllamaProvider` aimed at the outside host despite `allow_external_providers: false`. A validated config was already safe (`ModelProviderConfig` refuses `@` in `base_url`). The function's malformed-URL and empty-host branches were also untested (coverage: lines 17–20 missed, noted in the previous entry).
- Fix: `is_loopback_url` returns False for a non-string, for any URL containing a backslash, and for any URL whose netloc contains `@` (user information). Plain loopback URLs are unaffected. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_models.py `test_is_loopback_url_refuses_urls_whose_host_the_http_client_reads_differently` (10 cases), `test_is_loopback_url_accepts_plain_loopback_urls` (5 cases), `test_registry_blocks_a_backslash_userinfo_url_that_skipped_config_validation`. 5 fail without the change (verified by stashing `odysseus/`: 5 failed, 286 passed); the rest cover branches that already worked but were untested. `odysseus/models/loopback.py` is now at 100% line coverage.
- Suite: 291 passed (baseline 275, python3.12 venv outside the repo, cloud sandbox).
- Not done: other `urlparse`/urllib3 differences were not searched exhaustively (checked: `@` after the host, percent-encoded `@`, `[::1]`, trailing-dot `localhost.`). `localhost.` and IPv4-mapped IPv6 loopback are still reported as not loopback (safe direction). Still uncovered elsewhere: the Windows RAM branch of `_read_memory_bytes`, `/proc/meminfo` without `MemAvailable`, disk-space WARNING/CRITICAL branches. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Refuse any backslash and any user information outright instead of comparing against urllib3's parser. Reason: keeps `loopback.py` standard-library only and does not tie the gate to one client library's parsing; a local model server needs neither. Veto if a loopback URL with credentials must be supported (the config already refuses it).
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` disk check counts space reserved for root as unavailable

- Gap: `check_disk_space` (odysseus/health/diagnostics.py) computed `used / total`. On a volume with superuser-reserved blocks (ext4 default 5%), `total` includes space this process cannot write, so a volume full for the user (`free == 0`) showed ~95% used; with `disk_critical_percent` set to 97 it reported WARNING, with 99 OK, on a full disk. Its WARNING/CRITICAL branches were also listed as untested in the previous entry.
- Fix: percentage is `used / (used + free)` (what `df` shows); `free <= 0` is always CRITICAL; a volume reporting no size is CRITICAL instead of "0.0% used" OK. Detail line now ends with `, N.N GiB free`. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_disk_check_counts_reserved_blocks_as_unavailable`, `test_disk_check_percent_matches_df_with_reserved_blocks`, `test_disk_check_thresholds_and_empty_volume` (simulated `shutil.disk_usage`). All 3 fail without the change (verified by stashing `odysseus/`: 3 failed, 53 passed in test_health.py). Lines 100/102 of diagnostics.py (CRITICAL/WARNING returns) were uncovered before this run.
- Suite: 294 passed (baseline 291, python3.12 venv outside the repo, cloud sandbox).
- Not done: when the memory DB's directory does not exist yet, the disk check still falls back to the working directory rather than the nearest existing parent. Still uncovered: Windows RAM branch of `_read_memory_bytes`, `/proc/meminfo` without `MemAvailable`. Not run on Windows.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Treat a zero-size volume as CRITICAL (previously OK). Reason: it cannot hold the memory database, and reporting it as healthy is the unsafe direction. Veto if some platform reports a real data volume as size 0.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` disk check uses the nearest existing folder when the memory DB folder is missing

- Gap: `run_diagnostics` measured disk space at the memory DB's folder, but if that folder did not exist yet (first run, or `memory.db_path` pointing at a not-yet-created folder on another volume) it fell back to the working directory, which may be a different volume. Recorded as "Not done" in the previous entry.
- Fix: `odysseus/health/diagnostics.py`: new `_nearest_existing_dir(path)` returns the path or its nearest ancestor that is a directory (skips a same-named file; ends at `Path(".")` for a relative path with no existing parts); `run_diagnostics` uses it for the default disk path. Explicit `disk_path` unchanged. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated and the older note on the `.` fallback marked superseded.
- Test: tests/test_health.py `test_disk_check_uses_nearest_existing_folder_when_db_folder_is_missing` (DB two folders deep under tmp_path, working directory elsewhere, store not opened), `test_nearest_existing_dir`. Both fail without the change (verified by stashing `odysseus/`: 2 failed, 56 passed in test_health.py).
- Suite: 296 passed (baseline 294, python3.12 venv outside the repo, cloud sandbox).
- Not done: not run on Windows; a missing drive letter falls back to the working directory. Still uncovered: Windows RAM branch of `_read_memory_bytes`, `/proc/meminfo` without `MemAvailable`.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Nearest existing ancestor rather than reporting the check as WARNING ("folder missing"). Reason: the folder is created on first use, so a missing folder is normal on a fresh install; the ancestor is on the volume it will be created on. Veto if a missing data folder should be flagged.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` estimates available RAM when `/proc/meminfo` has no `MemAvailable`

- Gap: `_read_memory_bytes` (odysseus/health/diagnostics.py) returned None whenever `/proc/meminfo` lacked `MemAvailable` (kernels before 3.14, some container/compatibility layers), so the `hardware` check always said "RAM could not be determined" (WARNING) there even though the total and free figures were present. An existing but unreadable `/proc/meminfo` raised out of the reader. This branch was listed as uncovered in the previous four entries.
- Fix: parsing moved into `_parse_meminfo(text)`. `MemAvailable` is used when present; otherwise available = MemFree + Buffers + Cached + SReclaimable, capped at MemTotal. Without MemTotal or MemFree the result is still None. `_read_memory_bytes` takes an optional `meminfo` path (default `/proc/meminfo`, so callers are unchanged) and returns None on `OSError`/`UnicodeDecodeError`. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_meminfo_without_memavailable_estimates_available_ram` (simulated meminfo file under tmp_path, then `check_hardware` on the result), `test_meminfo_prefers_memavailable_and_handles_unusable_input` (MemAvailable preferred, estimate capped, missing fields, empty text, unreadable path). Both fail without the change (verified by stashing `odysseus/`: 2 failed, 58 passed in test_health.py).
- Suite: 298 passed (baseline 296, python3.12 venv outside the repo, cloud sandbox).
- Not done: the detail line does not say when the RAM figure is an estimate. The Windows RAM branch (`GlobalMemoryStatusEx`) is still untested. Not run on Windows or on a pre-3.14 kernel.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Estimate instead of keeping the WARNING. Reason: the estimate is the figure `free` showed before MemAvailable existed and is usually close; a permanent "could not be determined" WARNING hides real low-RAM conditions on those systems. It can overstate available RAM slightly (Cached includes some memory that cannot be freed). Veto if an estimate should be reported as WARNING or labelled in the output.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` Windows RAM branch is testable and fails safe

- Gap: the Windows branch of `_read_memory_bytes` (odysseus/health/diagnostics.py, `GlobalMemoryStatusEx`) had never been executed by any test; listed as uncovered in the last five entries. Its structure used `ctypes.c_ulong`, which is 4 bytes on Windows but 8 on Linux, so the layout (72 bytes off Windows instead of MEMORYSTATUSEX's 64) could not be checked here. A missing `windll`, an `OSError` from the call, or similar escaped as an exception instead of "RAM could not be determined".
- Fix: the branch moved into `_read_windows_memory(kernel32=None)` (kernel32 injectable; default `ctypes.windll.kernel32`). Fields are `c_uint32`/`c_uint64` (identical layout on Windows, now 64 bytes on every platform). `AttributeError`/`OSError` or a zero return give None. `_read_memory_bytes` calls it on win32 as before. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_windows_memory_reader_uses_memorystatusex_layout` (simulated kernel32 fills the struct; asserts dwLength == 64), `test_windows_memory_reader_failure_is_unknown_not_a_crash` (zero return, OSError, AttributeError, no windll off Windows), `test_read_memory_bytes_uses_windows_reader_without_proc_meminfo` (sys.platform patched to win32). All 3 fail without the change (verified by stashing `odysseus/`: 3 failed, 60 passed in test_health.py) — partly because the function did not exist; the old layout would also fail the 64-byte assertion off Windows (measured 72).
- Suite: 301 passed (baseline 298, python3.12 venv outside the repo, cloud sandbox).
- Not done: not run on Windows; the simulated kernel32 reads the struct via `ctypes.byref(...)._obj` (a CPython detail, test-only). The RAM detail line still does not say when the Linux figure is an estimate.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A failing Windows memory call is reported as "RAM could not be determined" (WARNING) rather than letting the exception reach the crashed-check handler. Reason: matches the Linux unreadable-meminfo behaviour and keeps the check's own wording. Veto if a ctypes failure should surface as a crashed check.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F073 `health` says when the RAM figure is an estimate

- Gap: since the previous-but-one entry, `check_hardware` on a Linux system without `MemAvailable` reported an estimated available-RAM figure (MemFree + Buffers + Cached + SReclaimable) that looked identical to an exact one. Recorded as "Not done" in the last two entries.
- Fix: odysseus/health/diagnostics.py: new private `_RamReading`, a 2-tuple subclass with an `estimated` flag (unpacks and compares exactly like `(total, available)`, so existing readers, tests and callers are unchanged). `_parse_meminfo` returns it with `estimated=True` on the estimate path only. `check_hardware` appends " (estimated: no MemAvailable)" to the detail when the reading carries the flag (`getattr` default False). Status thresholds unchanged. No config, schema, CLI or public interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_health.py `test_hardware_detail_says_when_ram_is_estimated` (meminfo files under tmp_path with and without MemAvailable, same 37.5% figure; only the estimate is labelled; a plain tuple reader is unlabelled). Fails without the change (verified by stashing `odysseus/`: 1 failed, 63 passed in test_health.py).
- Suite: 302 passed (baseline 301, python3.12 venv outside the repo, cloud sandbox).
- Not done: not run on Windows or on a pre-3.14 kernel. Windows readings are never labelled (GlobalMemoryStatusEx reports available RAM directly).
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Label in the detail text only, status unchanged. Reason: the estimate is usually close; flagging it as WARNING would hide real low-RAM conditions behind a permanent warning. Reversible; veto if the estimate should affect status or be a separate field.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F003 a reply that is not JSON is named as such

- Gap: odysseus/models/ollama_provider.py `generate` had an `except ValueError` branch for a non-JSON body (uncovered by any test), but with the real `requests` library it was dead code: `requests.exceptions.JSONDecodeError` subclasses `RequestException` as well as `ValueError`, so the earlier `RequestException` branch caught it. A 200 with an HTML/plain body (another program on the configured port) ended as "Ollama request failed after N attempt(s): Expecting value: line 1 column 1 (char 0)", which does not say what went wrong.
- Fix: only `resp.json()` is wrapped; its `ValueError` becomes a private `_NonJSONBody`, caught before `RequestException`, and the final error is `ModelProviderError("Ollama request to <url> failed after N attempt(s): the server answered with a body that is not JSON (is something other than Ollama listening on this address?)")`, chained from the original decode error. A stale "server said" from an earlier attempt is cleared. Retries, exception type and orchestrator fallback unchanged; the body is not quoted. Reordering the handlers was rejected because `InvalidURL`/`MissingSchema`/`InvalidHeader` are also `ValueError`s and would have been misreported. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_models.py `test_ollama_non_json_reply_is_named_and_not_quoted` (real loopback HTTP server returning HTML, real `requests`; 2 attempts made, message names the cause, prompt echoed in the body is not quoted, cause is a ValueError), `test_ollama_non_json_reply_from_any_session_gets_the_same_message` (stand-in session raising plain ValueError). Both fail without the change (verified by stashing `odysseus/`: 2 failed).
- Suite: 304 passed (baseline 302, python3.12 venv outside the repo, cloud sandbox).
- Not done: `health_check`'s unreadable `/api/tags` path already handled this correctly and is unchanged. Not run against a live Ollama process.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- A non-JSON body is still retried (`max_retries`), as before. Reason: a truncated body can be transient; changing retry policy is a separate decision. Veto if it should fail on the first attempt like a redirect.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F003 a bad `max_tokens` is refused, and the system prompt is proven to reach Ollama

- Gap: odysseus/models/ollama_provider.py `generate` lines that send `system_prompt` (as `system`) and `max_tokens` (as `options.num_predict`) were never run by any test (coverage run this session), so nothing showed that the persona and approved memories the orchestrator puts in the system prompt (F009 context) actually reach the model. `max_tokens` was unchecked: 0 was dropped silently, and a negative value went out as `num_predict`, which Ollama reads as "no limit" (-1) or "fill the context" (-2) — a bad cap became an unbounded reply.
- Fix: `generate` refuses a `max_tokens` that is not None or an int >= 1 (bool excluded) with `ModelProviderError`, before any request is sent (no retries). Valid values are sent as before. No config, schema, CLI or interface change. docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_models.py `test_ollama_provider_refuses_unusable_max_tokens_before_sending` (0, -1, -2, True, 1.5, "64"; nothing posted) — all 6 cases fail without the change (verified by stashing `odysseus/`: 6 failed, 64 passed in test_models.py). `test_ollama_provider_sends_system_prompt_and_max_tokens` and `test_ollama_orchestrator_memory_context_reaches_the_server` (orchestrator → OllamaProvider with an approved memory; the posted `system` field holds the persona and the memory) are coverage tests for existing behaviour and pass without the change.
- Suite: 312 passed (baseline 304, python3.12 venv outside the repo, cloud sandbox).
- Not done: `temperature` is still sent unchecked. `GenerationRequest` itself does not validate (other providers ignore `max_tokens`). Not run against a live Ollama process.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Refuse in `OllamaProvider` rather than validate in `GenerationRequest.__post_init__`. Reason: keeps the shared interface unchanged (no new exception from constructing a request); the provider is where the value becomes dangerous. Veto if the request type should validate for every backend.
- 0 is refused rather than treated as "no cap". Reason: the old behaviour (silently uncapped) was the surprising one; an explicit error is reversible. Veto if 0 should mean "use the server default".
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — F003 an unusable `temperature` is refused before sending

- Gap: the previous entry left `temperature` "still sent unchecked". odysseus/models/ollama_provider.py `generate` put `GenerationRequest.temperature` into `options` as given: `float("nan")`/`inf` were serialised by `requests` (stdlib `json`, `allow_nan=True`) as the bare tokens `NaN`/`Infinity`, which are not valid JSON, so the request body itself was malformed; a negative value, a string or None was sent to the server as a sampling setting.
- Fix: `generate` refuses a temperature that is not an int/float (bool excluded), not finite, or below 0 with `ModelProviderError("temperature must be a finite number of at least 0, got ...")`, before any request is sent (no retries). Valid values are sent unchanged. No config, schema, CLI or interface change (`GenerationRequest` still does not validate). docs/ARCHITECTURE.md "Recent fixes" updated.
- Test: tests/test_models.py `test_ollama_provider_refuses_unusable_temperature_before_sending` (-0.1, -1, nan, inf, -inf, True, "0.7", None; nothing posted with `max_retries=2`) — all 8 cases fail without the change (verified by stashing `odysseus/`: 8 failed, 75 passed in test_models.py). `test_ollama_provider_sends_a_usable_temperature_unchanged` (0, 0.0, 0.2, 1, 1.5) pins existing behaviour and passes without the change.
- Suite: 325 passed (baseline 312, python3.12 venv outside the repo, cloud sandbox).
- Not done: no upper bound is enforced (Ollama documents none; inventing one would refuse values a user may want). Not run against a live Ollama process.
- Remaining gaps: F003 is still untested against a live Ollama process (cannot be closed from this sandbox).

### Decisions

- Lower bound 0 and no upper bound. Reason: a negative temperature has no meaning as a sampling setting, while the useful maximum differs by model and is not documented as a hard limit. Veto if a cap (e.g. 2.0) is wanted.
- Same placement as `max_tokens` (in the provider, not `GenerationRequest`). Reason: keeps the shared interface unchanged; other providers ignore temperature.
- Still awaiting the user's choice from 2026-11-11 (audit log entry): relative `memory.db_path` / `audit_log_path` anchoring ((a) project root, (b) keep CWD and fix the description). Not acted on.

## 2026-11-17 — Milestone A: no meaningful gaps left (hourly run, log-only)

- Evidence: 325 tests pass on `dev` (python3.12 venv outside the repo, cloud sandbox); 104 log entries since the start of Milestone A, the last ~20 hardening single edge cases (health RAM/disk readers, Ollama request validation, non-JSON replies). Every gap listed in docs/ARCHITECTURE.md "Known Milestone A limitations" is a documented, intentional simplification (substring retrieval, no auto fact-extraction), not a defect.
- Only open items, neither closable from this sandbox: (1) F003 `OllamaProvider` has never run against a live Ollama process; (2) the 2026-11-11 decision on relative `memory.db_path` / `audit_log_path` anchoring awaits the user.
- No code change this run. No further changes will be made until the user says what is next.
- Proposal (not started): read-only compatibility audit against the real Odysseus once accessible, listing any adapters needed. Nothing is integrated into the live Odysseus until approved. Optional next steps needing approval: FTS5 retrieval in `MemoryStore.query`; moving to the next feature IDs in dependency order.
- Notification: push notification sent this run ("Milestone A has no meaningful gaps left"). Not to be sent again.

### Decisions

- Stop making micro-hardening commits and wait for direction. Reason: returns have dropped to single edge cases; further churn adds log noise. Veto by telling the next run what to build.

## 2026-11-19 — User direction: continue beyond Milestone A to F001–F134 (log-only)

- Direction received from the user (interactive message, 2026-11-19): "next run to focus on building rest of the features, push on to create the 134". This is the approval the 2026-11-17 entry was waiting for. Milestone A scope (F001, F003, F009, F073) is closed; next runs proceed through the remaining feature IDs in dependency order. Digital Twin/Avatar stays parked.
- Blocker for the next run: the repo has no `docs/FEATURE_CATALOGUE.md`. Only F001, F003, F009, F073 and F134 are mentioned anywhere in the repo, so the definitions of the other ~129 features are not available. Do not invent them. The L0–L5 permission-level definitions are also still missing.
- Until the catalogue is added, the next run should (1) check whether `docs/FEATURE_CATALOGUE.md` now exists and, if so, build the next feature in dependency order; (2) if it does not, log-only and ask once via notification for the catalogue (see Decisions); do not guess feature content.

### Decisions

- Recorded the approval here rather than editing the scheduled prompt. Reason: the stored hourly prompt still says "Milestone A only"; a run that follows it literally would refuse further work. The user needs to update the schedule's prompt to match (or tell the next run to treat this entry as authority). Reversible.
- Proposed ordering once the catalogue exists: foundations that F001–F073 already expose (permission model, audit/undo, scheduler, tool/plugin interface) before features that depend on them. Veto/replace with the catalogue's own dependency order.

## 2026-11-19 — Hourly run: catalogue still missing (log-only)

- Sync OK (fetch/checkout/pull/ls-remote all succeeded; dev at 4a3d36b before this entry). `docs/FEATURE_CATALOGUE.md` still does not exist; L0–L5 definitions still missing. No code change.
- Notification: push notification sent this run asking the user to add `docs/FEATURE_CATALOGUE.md` (and L0–L5 definitions). Not to be sent again for this event.
- Next recommended action: when the catalogue appears on dev, build the first feature in its dependency order; until then, runs are log-only (and need not add further entries unless something changes).

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 71ea1cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event was already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 32eff43). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8e26c9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e93c3de). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7fec2c6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8b6da7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3cae846). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent earlier today; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 66a5b2f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification for this event already sent on 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5a31200). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b925de0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ce78a14). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e144455). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6dcabc4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dba62c4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a5413e4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4afdb1e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a672402). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c99af86). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9dddc52). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 396a582). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b777e43). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at adfba30). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 950d0f5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 76d904d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at efc31e3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c85f1e4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9c54917). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8068a40). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9cc1a50). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 33a8107). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at efa2daa). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (use `python3.13 -m pytest`; `python` lacks pytest). Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f4092d9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7f3b0ad). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 70ffc39). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1cdd358). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3808d21). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8828a9d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6001573). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cc7e3d3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 98bc19f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e1559cc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 331f1c0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 20455cd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6e57635). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8fdf42f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 697b7ee). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 918e52c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0c1d48a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7e198e9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 435ef22). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 53d7eee). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at faa8391). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cb55533). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 433b9ef). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 15355cd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 010ca14). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3c2e8c1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c892f6f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d2cdd9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. Suite: 325 passed (python3.13). No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f0e35f5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. Suite: 325 passed (python3.13). No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e91991e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c1a847e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8244c6b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 53f6751). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7c0f768). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8ee6f85). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c931092). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bef288a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f3626d2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. Suite: 325 passed (python3.13; default `python` is 3.11 without pytest). No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 556ab8f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f3eed84). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9e43ae4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d5a0a09). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d4b407d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1f694b5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at acc226c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 92b3f3c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e40836f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8f5a227). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-23 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 70fca26). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 680386d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c7eaa07). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d586b8f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5ef7c57). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. Suite: 325 passed. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d58cfa). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bcbf9e9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 79431c0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at df51850). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0b997e7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4724ea8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 480cd1d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 551323d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 38604d2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7b0416a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9c2999a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3fe9034). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 956b0b0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0d8eef2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1404995). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ebb1771). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 82ba67d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-24 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a6b153e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 776db7b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6f33ce8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (use `python -m pip install -r requirements-dev.txt`; bare `pip` targets a different interpreter). Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d5fa9ee). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 409a5a5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f966353). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2c56d94). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d09d0bb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a3543a4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ed605b1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6867af2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 95452cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 205901d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ccf004f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aa8db56). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e7eb8a0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6b7ad52). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e92737b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 44c5715). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bea15a2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a1746bf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3a7c2e5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-25 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 390891f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5241cc9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 43a9781). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2fc2443). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3c9ded1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 21772b5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d4866c4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e4e062f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 957be2f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 828e35d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6fed8e6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e3fd5a8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f7f9a05). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1c6b9cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c2bfaa6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at daf09db). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ed9902c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3a71985). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at edc234a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b7148e4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d90336d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 43c1bdb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-26 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 82a137e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c0ba8f9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2d03dc0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 908319b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5005ac0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7b5cc30). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e41ff30). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e996365). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e606f26). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e015ce0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9700cf2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 67c5fa5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d27dd0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c59f6d0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 583ab57). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e47757f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 97137ad). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f1278c8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2ca1da0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e683c1f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7cbc36f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-27 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4255783). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9abb3dc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3d08ad4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9e6bf36). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 13a6c66). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b571972). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8728dc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 23de219). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 91d2cbc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (env note: `/usr/bin/python3` has pytest; `/usr/local/bin/python` does not). Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 38f96b8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5c0843e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d45d16f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a59e1f5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c1096c6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 58d1018). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 22d285c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3ad597a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9390bbb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3eb275d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: see run output. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fee9118). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 39550b7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4030fef). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4ac472c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-28 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a9957ab). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7b9a649). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run via `PYTHONPATH=. pytest -q`). Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d9d0317). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cf7a231). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (env needed `python -m pip install -r requirements-dev.txt`). Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a16edb1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c7c8530). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c6a20fe). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 23f84b1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3f93b10). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 395f3f1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5681f17). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ca1f0a7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8379484). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ba80bae). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4d37a9c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 73483d6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bd31aff). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b74a9a0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3cfabae). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 229bc5e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at adc7d2c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0111549). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (needs `python -m pip install -r requirements-dev.txt`, then `PYTHONPATH=. python -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-11-29 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at df883c0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d57ffd8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 43a92c1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 79e2650). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 435542c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1cf0080). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 568fc8c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ffdc831). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ff83eca). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 67d26ac). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d9b583d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: see run. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1e8400d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4348e18). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e883618). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d22b7a4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8ea4030). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2720c82). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (env note: use `python3 -m pip install -r requirements-dev.txt`; `python` here is 3.11 without deps). Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f4d5fa5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3828d31). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 44aa4b9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6bed37b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-11-30 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5ab5d97). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e4274b4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8f62e2a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 432bf41). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 12f4392). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e26e3c2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ed01bfd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d58d2e2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fff9239). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c92261d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 648793e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 79ecef6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 26eb624). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f4e8156). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a79541f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 37eb274). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.
- Note (same run): the 325-passed figure above was verified after the entry was written, using `python3.13 -m pytest` (the default `python` is 3.11 without pytest). Result: 325 passed.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a3594eb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e742ab6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-01 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c4d2a26). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dd0085d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b63c16f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cc87f22). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 588f0ee). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8b7e143). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e584cb5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d087cb5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bae120e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ba42c71). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 927ad19). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e6205a6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 38b9c96). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fb944b5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a65e888). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1488ec5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 03bebf0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (python3.13; note: use `python3 -m pip install -r requirements-dev.txt`, bare `pip` targets a different interpreter). Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 95a99b5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 151291f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6d6f5a4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e725f72). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-02 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7dc0193). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2b34cd0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5229b0b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 326c9a4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 26ea522). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 24f3419). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 418f66d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8a9773e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e2cb4fe). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9cdb478). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 95fbf49). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b318b76). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0f737ea). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 45bd7a7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`; `python` on PATH lacks pytest). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a6a1a1e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0491718). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3d09203). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4f6ba85). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fbda0b6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9672378). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5d73f39). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c864eb5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at addf22c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0cf865d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-03 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1723edc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8e8e65c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e896eb7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 78b9760). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 943de07). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b511975). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 643c566). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 50f883b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d084117). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2f01441). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5b35479). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1be48b1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d4f7e5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0e74097). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bd9121b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 13b9a20). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e9f2040). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8c0f796). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9680518). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed (run with `PYTHONPATH=. /usr/bin/python3 -m pytest`). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7adac82). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: see prior runs (325 passed). Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3f22204). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 27eabb9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-04 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6e3cdd1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 04873b3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6732a9d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite re-run (see below). Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5958b2e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 87bb4fb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 496cbca). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 32cec54). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 385922b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 175b94c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c099d24). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7c79ce8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 241b92c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at db22124). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 48cabef). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e26fd06). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0cad0bb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2325742). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f610204). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 184baf4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e7b21ec). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6427a5b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b5641ee). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2bfea99). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bb99f5f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-05 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e9cd229). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5a742d3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 67408d1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b6e9b53). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 13ee1be). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6b8f5e2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c26d338). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a94601d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a238e9d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4096a3a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4b31f5f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7c73368). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ad444a4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7580e4e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ee32986). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 44b5a09). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 91989e7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 029454b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 85995ea). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b9324f6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0a85dbc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-06 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b6fe6d5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3b96ba9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 738f9cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cd3c964). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 36816a5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 94967fc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bdcc1cb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2f8fd12). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cfd1db4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6c76023). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bceaefc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 75c4f40). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f99c822). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2bfd6d4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 040cbc0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3f4ae21). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 140ec85). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b62d7a9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fe38a5e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 36fb2d1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-07 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 719b651). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 54f11d5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ba263f9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a3880ce). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 36c57ac). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7cc2235). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fac87cc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b284beb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0e90785). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 65ae1ca). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 047cb5f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 37d912c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fe1a4f5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b4f8a11). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c71fe76). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 443d8a2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 247a101). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 551ca1d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aee6023). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f486c2b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-08 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e243217). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 285c072). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 160b863). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ceeb9a5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3cd4705). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a4d30c7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 33e07cc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a3faaa8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e8b3d8a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3159c10). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 656435a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c52af8e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7d7b572). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d3509b0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3e3bd40). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7bb6413). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2b29051). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c314e1f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 01cbf6d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7313774). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6247c20). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-09 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6c4f144). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at afc90c3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bf0188c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 21bae65). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 938beaf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b26f84c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 208a7f0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2cb073c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 151b675). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0d440d6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 00e6f9c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at eaf3646). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9c29989). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 66faf98). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b4b6ccf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c625304). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 10a55f2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: see prior runs (325 passed). Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5cbbbfd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9a72cdf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fa8a8ab). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 36f24d5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-10 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 17e61a3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9840d5b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a608226). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8b03a1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e53093b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1337964). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fef9588). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e640d5a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 78772e4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cd927ba). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4676b04). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e8a87e2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8396a20). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f9faddf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 472404e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 49898b3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 720e109). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c9fd6b6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 417182a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3e6e58a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-11 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 550fa4f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e6d7697). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c1a092c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 29e2853). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 649d153). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4e363b3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fd07035). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c891614). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2f3f26b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 15c31f2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7e5094f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 85fffa3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0e465b2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b312115). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2cbfadd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 26a8bab). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 80288b1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4037c9e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 62f11cc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 363a134). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6aca7ca). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f8a2250). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 38c2e71). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 48831cb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-12 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 72148ce). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 74e451a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8f95dfa). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 220de3c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f138815). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 27a6029). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 43025ab). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9a162f3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 040cd78). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 608bf51). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 02d2b24). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4314dbe). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bacc69d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 51be2db). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0fd7dfa). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2e541af). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 59c1ac4). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8b49cb8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fba3c42). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fbcfaa3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f4409ea). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-13 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3e3f798). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b00d0e7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 55194a6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 440bedd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 22ffe49). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2cbe324). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 30de4dc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 982c761). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2897d32). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 34a2603). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7b412a3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 95ad9ef). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a4ad035). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dc5e9f0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f7dd6cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f2d9469). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6dca7c8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fc1e10f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 09bd4eb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 11af712). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6d3eb18). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 87251e3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-14 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7daa5ef). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 65eea3e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e285ebc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3517f40). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 71aebc7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dc0a0b0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ada30b6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 908e813). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3282c39). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d796d7b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0be4752). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ee68f09). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3e6c3e7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3b638cf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d9d71c5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1f045f0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4fec442). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bc19133). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 06767c0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 17b7bf1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d734094). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 360da41). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-15 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 30bdc79). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7ea66d0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9bb2283). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2e016a7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8ad09eb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6c33c96). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b0dd422). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 12f9713). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 339e084). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7a66fa1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ee96bc5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1ff17e2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d7f7d62). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5ce6b17). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bc2fbcf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 13a6a72). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aa307da). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bd39b52). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aee3aa0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 968a5ae). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-16 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5da69bf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0a55a57). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c6c1ed3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0086c95). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 91ff108). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3de0939). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c51da8f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5ac7ddf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f0acd20). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f8127f9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 96ef42e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a58a4f9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aae5b3c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b46f7f8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 95aa73d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6c2cb74). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 69fc65c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fa25401). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9a4f5b3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-17 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5e23b92). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 36b788b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b16688f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9133e18). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 04eea53). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 34c4728). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b661d1a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5d904f6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ab77b69). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f8ec9c0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 471c147). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at b6dc14d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 17596bc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite re-run. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cd85b82). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6ac0dd5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c0877b8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 518341b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at edcb32b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a7dddc1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-18 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1c4dee6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at cc2592b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 67ea2b6). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 59d028c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d50f73). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1d5d996). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9d97e0b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at faca720). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5097be8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ccc6776). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0be7434). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 37ded6d). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1a706e2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c95e9e5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 82775a3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at bb57d45). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 810ca16). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7bcccd1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d516bb5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 75783db). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2fdbbcc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3ecb394). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-19 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1748a39). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dcb5f65). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 80aa019). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2195e91). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at d01031f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at fbb5651). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8356aa9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 7b0f81c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2f7dc09). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 65cb2a9). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f533b31). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 677da58). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 14b0e2a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 39c061f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0eaf6b5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 11db597). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 864e3d2). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3df111a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e6e6d81). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 33690d3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1b3d634). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-20 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c404016). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0675269). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at aecd10f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at c7851a1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 473225a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 54ff628). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at a58dd96). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 35fa5dd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at e580c6b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6fce483). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2e20f10). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2f215ea). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 98399ed). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3c48a0f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3cd97eb). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 51ca6d5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 469052e). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ceae5c3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at ab40e8b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at dc641c8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at 0117f0a). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at f4039f8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent. No code change. Full suite: 325 passed. Notification already sent 2026-11-19; not repeated.

## 2026-12-21 — F009 `memory.db_path` description corrected

- The field description said a relative path is taken from the project root; the CLI resolves it against the working directory. Text fixed in `odysseus/config.py` and `config/default.yaml`; no behaviour change, so no new test.
- Open (unchanged): running from another directory uses a different `data/` folder. Changing that would need a migration note for existing databases.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.

## 2026-12-22 — Hourly run: catalogue still missing (log-only, no notification)

- Sync OK (dev at da3dca0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 325 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 01:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at f52086c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 325 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 02:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at fe4e45f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 325 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 03:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2e9a71c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 325 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 unreadable or non-UTF-8 config file (run 04:41 UTC)

- Gap: a UTF-16 or cp1252 config file, or an impossible unquoted date, crashed every command (`health` included) with a traceback.
- Fix: `_read_yaml` in `odysseus/config.py` raises `ConfigError` for these and for `OSError`.
- Tests: 4 new cases in `tests/test_config.py`, all failing without the fix (verified via stash).
- Suite: 329 passed (baseline 325) on Python 3.13 and 3.12.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 05:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 885f5d1). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 329 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F009 non-Unicode text broke memory search (run 06:41 UTC)

- Defect: a tag holding a non-UTF-8 byte was accepted; once approved, every memory search failed and `chat` answered without memory. `memory search` and `approve --reviewer` with such a byte could end in a traceback.
- Fix (`odysseus/memory/store.py`): refuse such content, source, tags and reviewer names; replace the characters when matching search text and already-stored tags.
- Tests: 6 new cases in `tests/test_memory.py`, all failing before the fix. Two older audit tests failed when `test_memory.py` ran alone (record captured twice); fixed in the tests, assertions unchanged.
- Suite: 335 passed (baseline 329) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 config name with no value (run 07:41 UTC)

- Defect: a section header whose keys were all commented out (`model:`), or a bare `log_level:`, made every command (`health` included) fail validation, and environment overrides for that section could not apply.
- Fix: `load_config` in `odysseus/config.py` treats a top-level name with no value as not given, so defaults apply. No migration needed; only previously rejected files behave differently.
- Tests: 7 new cases in `tests/test_config.py`, all failing without the fix.
- Suite: 342 passed (baseline 335) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 CLI crashed on consoles that cannot encode stored text (run 08:41 UTC)

- Defect: with a cp1252, cp437 or ASCII output (Windows console code page or redirected output), `chat`, `memory list-pending` and `memory show` ended in a `UnicodeEncodeError` traceback when text had a character the encoding lacks.
- Fix: `odysseus/cli.py` shows such characters as backslash escapes; an error handler set through `PYTHONIOENCODING` is kept. `config show` uses JSON's own escapes in that case, so its output stays valid JSON. No migration needed.
- Tests: 7 new cases in `tests/test_cli.py`; 5 fail without the fix, the other 2 guard behaviour that already worked. Windows was simulated on Linux, not tested.
- Suite: 349 passed (baseline 342) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F003/F073 health check passed a non-Ollama server (run 09:41 UTC)

- Defect: a 200 answer from `/api/tags` that was not JSON (another program on the port) was reported healthy, while every `generate` call to it failed.
- Fix: `OllamaProvider.health_check` reports it unhealthy (diagnostics WARNING) without quoting the body. Valid JSON with an unreadable model list is still reported reachable, as decided on 2026-11-11. No migration needed.
- Tests: 2 new cases in `tests/test_models.py`, both failing without the fix. Simulated server only, no live Ollama.
- Suite: 351 passed (baseline 349) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 unbounded timeouts accepted by config (run 10:41 UTC)

- Defect: `inf` or `1e300` for `model.timeout_seconds` or `health.model_check_timeout_seconds` passed validation, then every Ollama call or health check raised `OverflowError` (chat fell back to echo; health reported critical).
- Fix: both are capped at 86400 seconds at load time. Migration note in `docs/INTEGRATION.md`; `config/default.yaml` comments state the range.
- Tests: 7 new cases in `tests/test_config.py`; the 6 rejection cases fail without the fix, the 7th guards the accepted limit.
- Suite: 358 passed (baseline 351) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings. Not covered: an `OllamaProvider` built directly in code, without config.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F009 unusable `memory.db_path` accepted by config (run 11:41 UTC)

- Defect: a blank or `:memory:` value passed validation. `""` and `:memory:` then failed with a confusing SQLite error; a whitespace-only value silently stored memories in a file named with those spaces.
- Fix: `odysseus/config.py` rejects all three at load time. Migration note in `docs/INTEGRATION.md`.
- Tests: 4 new cases in `tests/test_config.py`, all failing without the fix.
- Suite: 362 passed (baseline 358) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001/F003 unbounded `model.max_retries` accepted by config (run 12:41 UTC)

- Defect: `model.max_retries` had no upper limit. With a server that times out or answers 5xx, a huge value kept retrying, so in practice the fallback never answered.
- Fix: `odysseus/config.py` accepts 0 to 100. Migration note in `docs/INTEGRATION.md`; `config/default.yaml` comment states the range.
- Tests: 3 new cases in `tests/test_config.py`; the 2 rejection cases fail without the fix, the third guards the accepted limit.
- Suite: 365 passed (baseline 362) on Python 3.13. Self-review against `jarvis-review`: no open findings. Not covered: an `OllamaProvider` built directly in code, without config.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F009 one non-text `content` value broke all submissions and searches (run 13:41 UTC)

- Defect: a row whose `content` had been hand-edited to a BLOB made every `submit_candidate` raise a raw `TypeError` and every memory search fail, including searches unrelated to that row.
- Fix: `odysseus/memory/store.py` leaves non-text content out of the duplicate check and the search text. `health` still reports the row and `quarantine` still moves it aside. No migration needed.
- Tests: 1 new case in `tests/test_memory.py`, failing without the fix.
- Suite: 366 passed (baseline 365) on Python 3.13 and 3.12. Self-review against `jarvis-review`: approve. Not checked: a TEXT value holding invalid UTF-8 bytes.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F009 stored TEXT that is not UTF-8 broke all of memory (run 14:41 UTC)

- Defect (the case left unchecked at 13:41): one stored value with invalid UTF-8 bytes could fail every memory search and submission, stop `health` checking the store, and make `memory quarantine` fail.
- Fix (`odysseus/memory/store.py`): such a row is now one corrupt row; `health` names it, and quarantine/restore copy it byte for byte. No migration needed.
- Tests: 7 new cases in `tests/test_memory.py`, all failing without the fix.
- Suite: 373 passed (baseline 366) on Python 3.13 and 3.12. CLI checked end to end (`show`, `health`, `quarantine`, `list-quarantined`). Self-review against `jarvis-review`: no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001/F003 unusable `model.base_url` accepted by config (run 15:41 UTC)

- Defect: an invalid port, a space or empty label in the host, or a `?` / `#` passed validation, then every model call failed. Port 0 silently connected to port 80.
- Fix: `odysseus/config.py` rejects these at load time. Migration note in `docs/INTEGRATION.md`.
- Tests: 14 new cases in `tests/test_config.py`; the 9 rejection cases fail without the fix, the 5 others guard accepted URLs.
- Suite: 387 passed (baseline 373) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings. Not covered: an `OllamaProvider` built directly in code.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 rejected `model.base_url` printed its password (run 16:41 UTC)

- Defect: a `base_url` with `user:pass@` was refused, but the error repeated the whole value, password included, on the terminal.
- Fix (`odysseus/config.py`): when `model.base_url` is rejected, the error lists the problems without input values and keeps no chained cause. No migration needed.
- Tests: 4 new cases in `tests/test_config.py`, all failing without the fix.
- Suite: 391 passed (baseline 387) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings. Not covered: a YAML syntax error on the same line can still quote it.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — F001 `model:` written as a URL printed its password (run 17:41 UTC)

- Defect: `model: http://user:pass@host` (the section given as a bare string) was rejected with an error that repeated the value, password included.
- Fix (`odysseus/config.py`): errors on the `model` section itself are redacted like `model.base_url` errors. No migration needed.
- Correction to the 16:41 note: a YAML syntax error does not quote the line. PyYAML omits the source line when reading from a file, as the loader does; 4 guard cases now cover this.
- Tests: 5 new cases in `tests/test_config.py`; 1 fails without the fix, 4 guard existing behaviour.
- Suite: 396 passed (baseline 391) on Python 3.13. Python 3.12 not run (no pytest for it in this container). Self-review against `jarvis-review`: no open findings. Not covered: an undefined YAML alias name is still quoted in its error.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 18:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at ae62bec). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 19:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 255f667). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Read through `ollama_provider.py`, `loopback.py`, `diagnostics.py` and `orchestrator.py`; found no defect worth changing.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 20:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at af9dbdf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed. Notification sent 2026-11-19; not repeated.
- Probed a blank `audit_log_path` (file and env): correctly refused. No defect found.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Hourly run 21:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 144d5da). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: add the catalogue to `docs/` on `dev`, or pause the hourly routine until it is there.

## 2026-12-22 — Feature status record and compatibility audit proposal (run 22:41 UTC)

- Added `docs/FEATURE_STATUS.md` (F001, F003, F009, F073 all TESTED; other IDs SPECIFICATION REQUIRED; open questions for the owner). It is not the catalogue and invents no definitions.
- Added `docs/COMPATIBILITY_AUDIT.md`: the read-only audit of the real Odysseus, PROPOSED and not performed. It had been noted on 2026-11-17 but never written up.
- No code change. Full suite: 396 passed (Python 3.13). The two CLI commands in the audit document were run here with no Ollama server (health warns, chat falls back to echo). Self-review against `jarvis-review` (documentation only): no open findings.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-22 — Hourly run 23:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 732a70b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Probed oversized entry ids, an oversized search limit and an undefined YAML alias: errors are handled without tracebacks (the alias name is still quoted, as noted at 17:41). No change made.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 00:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 14f35ad). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Probed bad CLI inputs (empty content, NaN confidence, oversized id, directory as database or config path, non-UTF-8 config): each reported without a traceback.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 01:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at ee6e063). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 396 passed. Notification sent 2026-11-19; not repeated.
- Probed a model reply holding a lone surrogate (simulated server, UTF-8 and cp1252 output): shown escaped, no traceback.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — F001/F003/F009 very deeply nested input raised RecursionError (run 02:41 UTC)

- Defect: a very deeply nested config file ended in a raw traceback. By the same route, such a JSON model reply escaped `ModelProviderError` (so no fallback), and such a stored `tags` value broke every memory search and submission.
- Fix: `config.py`, `models/ollama_provider.py` and `memory/store.py` handle `RecursionError` like other unreadable input. No migration needed.
- Tests: 4 new cases (config, 2 model, memory), all failing without the fix.
- Suite: 400 passed (baseline 396) on Python 3.13. Python 3.12 not run (no pytest for it here). Simulated server only. Self-review of this change against `jarvis-review`: approve.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Full suite verified on Python 3.12 (run 03:41 UTC)

- Sync OK (dev at 6ef273b). Earlier runs recorded Python 3.12 as not run. It works through a temporary virtual environment: `/usr/bin/python3.12 -m venv <dir>`, then `<dir>/bin/pip install -r requirements-dev.txt`.
- Suite: 400 passed on Python 3.12.3 and 400 passed on Python 3.13. Linux only; Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 04:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at ef4cd96). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 05:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at cd48355). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 06:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at f0381e8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 07:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9829199). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Probed 8 processes submitting the same memory to a new database, 40 rounds: no errors, one row each time.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 08:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at efb2f44). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 09:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at ba54885). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 10:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5e2ec0b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 400 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Probed odd YAML shapes (non-text keys, wrong section types, NaN numbers, self-referencing aliases): no tracebacks. No change made.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — F001 CLI traceback when the output reader closed early (run 11:41 UTC)

- Defect: `memory list-pending | head -1` ended in a raw `BrokenPipeError` traceback.
- Fix: `odysseus/cli.py` flushes inside `main()` and, on a broken pipe, exits 1 without a traceback. No migration needed.
- Tests: 2 new cases in `tests/test_cli.py` (buffered and unbuffered), both failing without the fix.
- Suite: 402 passed (baseline 400) on Python 3.13 and 3.12. Self-review against `jarvis-review`: no open findings. Linux only; Windows reports a closed pipe differently and was not tested.
- Also probed concurrent approve/reject of one entry (300 trials, 2 processes): exactly one succeeded each time. No change made.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 12:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 033b9a5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 402 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 13:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b5ce9e5). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 402 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-23 — Hourly run 14:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1236e99). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 402 passed. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-26 — F001 Ctrl-C printed a traceback (run 18:41 UTC)

- Defect: interrupting a command (for example `chat` waiting on a slow model) ended in a raw `KeyboardInterrupt` traceback.
- Fix: `odysseus/cli.py` prints `interrupted` on stderr and exits 130. No migration needed.
- Tests: 1 new case in `tests/test_cli.py`, failing without the fix.
- Suite: 403 passed (baseline 402) on Python 3.13 and 3.12. Self-review of this change against the `jarvis-review` checklist: approve. Interrupt is raised in the test, not sent as a real signal; an interrupt during startup imports is not covered.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-26 — Hourly run 19:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b42d1d3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 403 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-26 — Hourly run 21:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b379a3b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 403 passed. CLI probes on a temporary database (blank and out-of-range `remember` inputs, oversized entry ids, blank `chat` and `search`) all gave clean messages. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-26 — Hourly run 22:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at c918c1b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 403 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-26 — F001 repeated YAML config key silently discarded settings (run 23:41 UTC)

- Defect: a key written twice in the config file (for example two `memory:` sections) kept only the last, with no message.
- Fix: `odysseus/config.py` refuses it with a `ConfigError` naming the key and line. Compatibility note in `docs/ARCHITECTURE.md`: such a file loaded before and no longer does.
- Tests: 2 cases fail without the fix, plus 1 guard for `<<` merge overrides.
- Suite: 406 passed (baseline 403) on Python 3.13 and 3.12. Self-review of this change against the `jarvis-review` checklist: approve. Linux only.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 00:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9d1ebc3). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 01:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 05eae4b). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 02:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at cce23c8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 03:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 88b9613). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 04:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5f2afa0). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 05:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 83af1c8). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 07:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 66d215f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 08:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 8edc0f7). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 09:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8813cc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 10:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at e19c68f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). A short read of the model provider, loopback check, logging and identity code found no new defect. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 11:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 799ac34). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.12). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 12:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1f7252f). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 13:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at bbd425c). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). CLI probes with odd input (non-UTF-8 config and text, directory paths, ASCII terminal, control characters) found no new defect. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 14:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 80a9263). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). A short read of the loopback check, audit logging and the memory review-decision path found no new defect. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 15:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 3b6edfc). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Probed `OllamaProvider` with malformed URLs and timeouts: the config rejects the bad values tried for `base_url` (by reading the validator) and non-positive timeouts; only direct construction with a bad timeout raises a bare `ValueError`. Not changed. Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 16:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 61123bf). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 18:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at f2920cd). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 406 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F001 fix (9d1ebc3). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 19:41 UTC: F003 timeout contract fix (no notification)

- Sync OK (dev at 677686b). Catalogue and L0–L5 definitions still absent; F002 onwards stays blocked.
- Fixed the gap noted at 15:41: a directly constructed `OllamaProvider` with a bad timeout leaked `ValueError`/`OverflowError`. Now `ModelProviderError` from `generate`, unhealthy from `health_check`.
- Full suite: 413 passed (Python 3.13); the 7 new tests fail without the fix. Self-review against the `jarvis-review` checklist: no network, permission or stored-data change; tuple timeouts are now refused (noted in ARCHITECTURE.md).
- Notification: none; the catalogue request was sent 2026-11-19 and is not repeated.
- Last completed: this fix. Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 20:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5925460). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 413 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F003 timeout fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 21:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b27a830). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 413 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F003 timeout fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 22:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at f5ab351). `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. No code change. Full suite: 413 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F003 timeout fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-27 — Hourly run 23:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 2566f07). `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. No code change. Full suite: 413 passed (Python 3.13). A read of the orchestrator, audit logging and provider registry found no new defect. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 00:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 9cf4707). `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. No code change. Full suite: 413 passed (Python 3.13). Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 01:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 93ae40d). `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. No code change. Full suite: 413 passed. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 02:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 5a59094). Suite: 413 passed on Python 3.12, Linux. Windows not run.
- Brief read of `logging_setup.py`, `models/loopback.py` and `core/identity.py`: no new defect seen. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 03:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at ff28482). Full suite: 413 passed (Python 3.13, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 04:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at e9bc459). Full suite: 413 passed (Python 3.13, Linux). Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 05:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 507b0ec). Full suite: 413 passed (Python 3.13, Linux). Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 06:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at e14479c). Full suite: 413 passed (Python 3.13, Linux). Python 3.12 and Windows not run. No code change.
- Probed CLI output with `PYTHONIOENCODING=cp1252` (`remember`, `list-pending`, `show`, `health`, `--help`, `chat`): no traceback.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 07:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 4fb73cb). Full suite: 413 passed (Python 3.13, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 08:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at d81e122). Full suite: 413 passed (Python 3.13, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 09:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b81aa68). Full suite: 413 passed (Python 3.13, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 10:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 058ef35). Full suite: 413 passed (Python 3.13.18, Linux). Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 still undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 11:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at d300691). Full suite: 413 passed on Python 3.12.x and 3.13.18, Linux. Windows not run. No code change.
- Short read of the memory submit and review-decision paths: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 12:42 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at b8b908f). Full suite: 413 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 13:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 46d0cb1). Full suite: 413 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 14:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 6cbb9ef). Full suite: 413 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 15:41 UTC: catalogue still missing (log-only, no notification)

- Sync OK (dev at 1609f28). Full suite: 413 passed (Python 3.13.18, Linux). Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: F003 fix (5925460). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 16:41 UTC: audit log handle leak fixed

- Sync OK (dev at b91a0bd). Baseline: 413 passed (Python 3.13.18, Linux).
- Fixed: calling `configure_logging` again dropped the old audit `FileHandler` without closing it, leaving the file open (locked on Windows). Old handlers are now removed and closed (`odysseus/logging_setup.py`, `tests/test_logging_setup.py`).
- Full suite after the change: 415 passed. Windows and Python 3.12 not run.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: this fix. Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 17:41 UTC: suite confirmed on Python 3.12 (no notification)

- Sync OK (dev at 3a82288). Full suite: 415 passed on Python 3.13.18 and on Python 3.12 (Linux, scratch venv). Windows not run. No code change.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: audit log handle fix (3a82288). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 18:41 UTC: no code change (no notification)

- Sync OK (dev at b9a5a18). Full suite: 415 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run this time.
- `docs/FEATURE_CATALOGUE.md` and L0–L5 definitions still absent, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 19:41 UTC: no code change (no notification)

- Sync OK (dev at 7d92963). Full suite: 415 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 20:41 UTC: no code change (no notification)

- Sync OK (dev at 8c0409a). Full suite: 415 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/health/diagnostics.py`: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 21:41 UTC: config override crash fixed (no notification)

- Sync OK (dev at 84ee210). Baseline: 415 passed (Python 3.13.18, Linux).
- Fixed: `load_config(overrides={"log_level": "DEBUG"})` raised a raw `TypeError`. Top-level overrides now apply; a section that the file wrote as a non-mapping is still rejected with `ConfigError` (`odysseus/config.py`, `tests/test_config.py`). Only tests pass `overrides` today.
- Full suite after the change: 417 passed. Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 22:41 UTC: no code change (no notification)

- Sync OK (dev at 94ecec5). Full suite: 417 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed the CLI with oversized ids and limit, invalid Unicode and a NaN confidence: no crash or traceback in the cases tried.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-28 — Hourly run 23:41 UTC: no code change (no notification)

- Sync OK (dev at b70c334). Full suite: 417 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/models/ollama_provider.py`: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 00:41 UTC: no code change (no notification)

- Sync OK (dev at 9a77f17). Full suite: 417 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 01:41 UTC: unusable path crash fixed (no notification)

- Sync OK (dev at f7f6158). Baseline: 417 passed (Python 3.13.18, Linux).
- Fixed: a null byte in `memory.db_path` (`"a\\0b"` in YAML) made the CLI print a raw `ValueError` traceback. `memory.db_path` and `audit_log_path` with a null byte or unpaired surrogate are now a `ConfigError` (`odysseus/config.py`, `tests/test_config.py`, `docs/INTEGRATION.md`).
- Full suite after the change: 421 passed. Python 3.12 and Windows not run.
- Review: the `jarvis-review` skill could not be invoked ("Unknown skill"), so its checklist file was read and applied as a self-review.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: this fix. Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 02:41 UTC: no code change (no notification)

- Sync OK (dev at f65233d). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed the CLI with a corrupt database, a directory or file in the way of the database and audit paths, and malformed config files: no traceback in the cases tried.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 03:41 UTC: no code change (no notification)

- Sync OK (dev at 776c045). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/models/loopback.py` and `odysseus/core/orchestrator.py`: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 04:41 UTC: no code change (no notification)

- Sync OK (dev at 5205bab). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed `memory remember` (content, source, tags) and `chat` with invalid UTF-8 arguments: no traceback.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 05:41 UTC: no code change (no notification)

- Sync OK (dev at 876e418). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 06:41 UTC: no code change (no notification)

- Sync OK (dev at b3e9ea2). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 07:41 UTC: no code change (no notification)

- Sync OK (dev at f40a2eb). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/memory/store.py` and a few CLI edge-case inputs: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 08:41 UTC: no code change (no notification)

- Sync OK (dev at 269ab45). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/models/ollama_provider.py`: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 09:41 UTC: no code change (no notification)

- Sync OK (dev at 02e17bb). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 10:42 UTC: no code change (no notification)

- Sync OK (dev at f5aadda). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 11:41 UTC: no code change (no notification)

- Sync OK (dev at 7d7f6ee). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed `health` with six malformed `model.base_url` values: no traceback in the cases tried.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 12:41 UTC: no code change (no notification)

- Sync OK (dev at 9677c75). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of `odysseus/cli.py`: no new defect seen.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 15:41 UTC: no code change (no notification)

- Sync OK (dev at 5cc8554). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed `memory approve/reject/forget/quarantine/restore-quarantined/show` with an id beyond SQLite's integer range: each reports no such entry.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 16:41 UTC: no code change (no notification)

- Sync OK (dev at f3482fc). Full suite: 421 passed on Python 3.13.18 and 3.12.3 (Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 17:41 UTC: no code change (no notification)

- Sync OK (dev at c00ddf2). Full suite: 421 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Probed CLI with bad config files and paths, an unwritable audit path, a closed output pipe and ASCII stdout: no traceback seen. Minor: `--config <directory>` says "not found"; left as is.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: unusable path fix (f65233d). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 18:41 UTC: clearer error for a directory as --config (no notification)

- Sync OK (dev at 00dcea7). Baseline: 421 passed (Python 3.13.18, Linux).
- Fixed the minor item from the 17:41 run: an existing non-file config path was reported as "not found"; it now says "path is not a file" (`odysseus/config.py`, `tests/test_config.py`).
- Full suite after the change: 422 passed. Python 3.12 and Windows not run. Review: self-check of the diff only.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: this fix. Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 19:41 UTC: no code change (no notification)

- Sync OK (dev at f6f79be). Full suite: 422 passed on Python 3.13.18 and 3.12.3 (Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 20:41 UTC: no code change (no notification)

- Sync OK (dev at 8b9c5d4). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 21:41 UTC: no code change (no notification)

- Sync OK (dev at 8380d88). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 22:41 UTC: no code change (no notification)

- Sync OK (dev at 45f8892); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-29 — Hourly run 23:41 UTC: no code change (no notification)

- Sync OK (dev at b66ac0c). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 00:41 UTC: no code change (no notification)

- Sync OK (dev at 3c07ccc). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 01:41 UTC: no code change (no notification)

- Sync OK (dev at 6cd340b); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 03:41 UTC: no code change (no notification)

- Sync OK (dev at 302f7e7); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 04:41 UTC: no code change (no notification)

- Sync OK (dev at 0d51122); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 05:41 UTC: no code change (no notification)

- Sync OK (dev at 63639b3); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 06:41 UTC: no code change (no notification)

- Sync OK (dev at 938afc1); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 07:41 UTC: no code change (no notification)

- Sync OK (dev at 33ff88d); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 08:41 UTC: no code change (no notification)

- Sync OK (dev at 677c960). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Read of the memory search matching lines: case folding and wildcard escaping are handled; no change.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 09:41 UTC: no code change (no notification)

- Sync OK (dev at 46976c6). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 11:41 UTC: no code change (no notification)

- Sync OK (dev at 27dd0f2); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 12:41 UTC: no code change (no notification)

- Sync OK (dev at 56f4630). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 13:41 UTC: no code change (no notification)

- Sync OK (dev at c080276); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at f6f79be). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 14:41 UTC: no code change (no notification)

- Sync OK (dev at 2b727cc); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 15:41 UTC: no code change (no notification)

- Sync OK (dev at 2f2b2fe); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 16:41 UTC: no code change (no notification)

- Sync OK (dev at 738e3c0); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 17:41 UTC: no code change (no notification)

- Sync OK (dev at cc086fb); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 18:41 UTC: no code change (no notification)

- Sync OK (dev at 1d53268); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 19:41 UTC: no code change (no notification)

- Sync OK (dev at 53dd939). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 21:41 UTC: no code change (no notification)

- Sync OK (dev at c22ed27); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 22:41 UTC: no code change (no notification)

- Sync OK (dev at 642c999); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-30 — Hourly run 23:41 UTC: no code change (no notification)

- Sync OK (dev at ac74b30); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 00:41 UTC: no code change (no notification)

- Sync OK (dev at 3a9dd06); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 01:41 UTC: no code change (no notification)

- Sync OK (dev at 4359f8d); `main` has no commits that `dev` lacks. Full suite: 422 passed on Python 3.13.18 and also 422 passed on Python 3.12 (`/usr/bin/python3.12`, temporary venv), Linux. Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 02:41 UTC: no code change (no notification)

- Sync OK (dev at b0d7830); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 03:41 UTC: no code change (no notification)

- Sync OK (dev at 8567eb3); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 04:41 UTC: no code change (no notification)

- Sync OK (dev at f9bb1e8); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 05:41 UTC: no code change (no notification)

- Sync OK (dev at 2c609c2); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 06:41 UTC: no code change (no notification)

- Sync OK (dev at 220ce86); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 07:41 UTC: no code change (no notification)

- Sync OK (dev at e4a93a3); `main` has no commits that `dev` lacks (main 47e00b6). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 09:41 UTC: no code change (no notification)

- Sync OK (dev at 7fbdef6). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 10:41 UTC: no code change (no notification)

- Sync OK (dev at 2ec09c9); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 11:41 UTC: no code change (no notification)

- Sync OK (dev at 815fe14); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 12:41 UTC: no code change (no notification)

- Sync OK (dev at f02833e); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 13:41 UTC: no code change (no notification)

- Sync OK (dev at 5eef02c); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 01:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 14:41 UTC: no code change (no notification)

- Sync OK (dev at 6797099); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed on Python 3.13.18 and on 3.12 (Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 15:41 UTC: no code change (no notification)

- Sync OK (dev at e465ace); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 14:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 16:41 UTC: no code change (no notification)

- Sync OK (dev at 2509a16); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 14:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 17:41 UTC: no code change (no notification)

- Sync OK (dev at 80ead1e); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed on Python 3.13.18 and 422 passed on Python 3.12.3 (Linux, fresh venv). Windows not run.
- Probed the CLI `memory show/approve/search` with oversized and negative numbers: each gave a clean message, no traceback. No change needed.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 18:41 UTC: no code change (no notification)

- Sync OK (dev at d7554bb); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 17:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 19:41 UTC: no code change (no notification)

- Sync OK (dev at 2868b64); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 17:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 20:41 UTC: no code change (no notification)

- Sync OK (dev at 3a3a65d); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 not re-run (last: 422 passed at 17:41). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent, and L0–L5 definitions not established, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 21:41 UTC: no code change (no notification)

- Sync OK (dev at 7a46d6c). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- Smoke-ran CLI edge inputs (empty, out-of-range, non-UTF-8, closed pipe): no traceback or unhandled error seen.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 22:41 UTC: no code change (no notification)

- Sync OK (dev at 0aa8783). Full suite: 422 passed (Python 3.13, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2026-12-31 — Hourly run 23:41 UTC: no code change (no notification)

- Sync OK (dev at 1323976); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 00:41 UTC: no code change (no notification)

- Sync OK (dev at 7b48f72). Full suite: 422 passed on Python 3.13.18 and 422 passed on Python 3.12.3 (Linux), first run of the new year. Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 01:41 UTC: no code change (no notification)

- Sync OK (dev at 3720223); `main` has no commits that `dev` lacks. Full suite: 422 passed on Python 3.13.18, and on Python 3.12 (Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 02:41 UTC: no code change (no notification)

- Sync OK (dev at 546ad27). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 03:41 UTC: no code change (no notification)

- Sync OK (dev at 09db69c); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 05:42 UTC: no code change (no notification)

- Sync OK (dev at a2480b4); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 06:42 UTC: no code change (no notification)

- Sync OK (dev at d8b3169); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 07:41 UTC: no code change (no notification)

- Sync OK (dev at 5b8f9fb); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 08:41 UTC: no code change (no notification)

- Sync OK (dev at e337a90); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 09:41 UTC: no code change (no notification)

- Sync OK (dev at f4aaf10); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 10:41 UTC: no code change (no notification)

- Sync OK (dev at c7a4322); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 11:41 UTC: no code change (no notification)

- Sync OK (dev at 1b047e6); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 12:41 UTC: no code change (no notification)

- Sync OK (dev at eb19551); `main` has no commits that `dev` lacks. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 13:41 UTC: no code change (no notification)

- Sync OK (dev at a9e400c). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 14:41 UTC: no code change (no notification)

- Sync OK (dev at 2f06fcc). Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 15:41 UTC: no code change (no notification)

- Sync OK (dev at c01f894); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 16:41 UTC: Python 3.12 validation, no code change (no notification)

- Sync OK (dev at bc5496e); `main` (47e00b6, per `ls-remote`) unchanged.
- Full suite: 422 passed on Python 3.12.3 (fresh venv, `requirements-dev.txt`, Linux) and on 3.13.18. This closes the "Python 3.12 not run" note in earlier entries. The system has `/usr/bin/python3.12`, so later runs can repeat it. Windows still not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 17:41 UTC: no code change (no notification)

- Sync OK (dev at 300bf45); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, Linux). Python 3.13 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 18:41 UTC: no code change (no notification)

- Sync OK (dev at ab6533e); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12, Linux). Python 3.13 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 19:41 UTC: no code change (no notification)

- Sync OK (dev at 1bd65bd); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12, Linux). Python 3.13 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 20:41 UTC: no code change (no notification)

- Sync OK (dev at cf60d4e); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 21:41 UTC: no code change (no notification)

- Sync OK (dev at 543b205); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12, Linux). Python 3.13 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-01 — Hourly run 22:41 UTC: no code change (no notification)

- Sync OK (dev at dd590e8); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, Linux). Python 3.13 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 00:41 UTC: no code change (no notification)

- Sync OK (dev at cdf253f); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 03:41 UTC: no code change (no notification)

- Sync OK (dev at 7149370); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 04:41 UTC: no code change (no notification)

- Sync OK (dev at 23db3d0); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, fresh venv, Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 05:41 UTC: no code change (no notification)

- Sync OK (dev at 7008ea2); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, fresh venv, Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 06:41 UTC: no code change (no notification)

- Sync OK (dev at 101b9fd); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, fresh venv, Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 07:41 UTC: no code change (no notification)

- Sync OK (dev at e125ce7); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 08:41 UTC: no code change (no notification)

- Sync OK (dev at ce56094); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, fresh venv, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 09:41 UTC: no code change (no notification)

- Sync OK (dev at b6a01a3); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.13.18, fresh venv, Linux). Python 3.12 and Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.

## 2027-01-02 — Hourly run 10:41 UTC: no code change (no notification)

- Sync OK (dev at daad333); `main` (47e00b6, per `ls-remote`) unchanged. Full suite: 422 passed (Python 3.12.3, fresh venv, Linux). Windows not run.
- `docs/FEATURE_CATALOGUE.md` still absent and L0–L5 undefined, so F002 onwards stays blocked. Notification sent 2026-11-19; not repeated.
- Last completed: config path message fix (f6f79be). Current and next feature: none until the catalogue is there.
- Next: the owner supplies the catalogue, authorises the audit, or pauses the hourly routine.
