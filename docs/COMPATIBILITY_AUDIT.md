# Read-only compatibility audit against the real Odysseus (PROPOSED)

Status: **proposal, not performed.** Nothing here has looked at or
changed the real Odysseus installation, the target PC or its model
server. It needs the owner's authorisation and access to a copy of the
Odysseus source.

## Rules for the audit

- Read files only. Do not run, install into, or edit the Odysseus
  installation, and do not open its live database for writing.
- Do not copy secrets, personal data or memory contents into this
  repository. Record names, types and schemas, not values.
- Work from a copy of the source where possible.
- Any integration that follows is a separate, separately authorised step.

Running this repository's own code is not read-only: it creates its
memory database and audit log under `data/`. Run it only from a clone of
this repository, never from inside the Odysseus folder.

## What to check

The numbered assumptions are in `INTEGRATION.md`, "Assumptions to verify
against the original Odysseus repository".

| # | Question about the real Odysseus | Compare with | If it differs |
|---|---|---|---|
| 1 | Is there already a package or folder called `odysseus`? Which Python version runs it? | Package `odysseus/`; Python 3.10+ (assumption 1) | Rename this package, or raise the version question |
| 2 | How does it call models? Which server, address and API? | `ModelProvider`, `OllamaProvider` (assumptions 2, 5) | New `ModelProvider` subclass |
| 3 | Where does it keep memories or facts? What fields, how much data? | `MemoryStore` methods and schema (assumption 3) | Memory adapter, or migration with every record left PENDING |
| 4 | Can anything write a trusted memory without review? | Review inbox (assumption 4) | Decide the trust model before merging |
| 5 | Does it send prompts or data off the machine? | `identity.allow_external_providers` (assumption 6) | List each destination for the owner to approve or remove |
| 6 | Does it have its own persona, permission or logging system? | `JarvisIdentity`, `audit()` | Identity or audit adapter |
| 7 | Does it already report health? | `odysseus/health/` | Reuse, or wrap its checks |
| 8 | Which dependency versions does it pin? | `requirements.txt` | Widen or adapt, then rerun the tests |

## Output

For each row: what was found (file and line), one of *reuse as is*,
*adapter needed*, *migration needed*, *conflict* or *missing*, and the
suggested next step. Anything not looked at is recorded as not checked.

## Checks that need the target PC

These are not part of the read-only audit, but are the two gaps the
tests in this repository cannot close. From a clone of this repository
on that PC, with its Ollama server running:

1. `python -m pytest`
2. In a copy of `config/default.yaml`, set `model.provider: ollama` and
   `model.model_name` to an installed model; then run
   `python -m odysseus.cli --config <copy> health` and
   `python -m odysseus.cli --config <copy> chat "hello"`.
