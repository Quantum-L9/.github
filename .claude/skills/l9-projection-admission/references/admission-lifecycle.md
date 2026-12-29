<!-- L9_META
schema: 1
parent: l9-projection-admission
layer: reference
role: authority-and-lifecycle
version: 2.0.0
status: active
-->

# Admission lifecycle and authority

## Authority (read these, do not paraphrase from memory)

| Source | Decides |
| --- | --- |
| `semantics/authority_model.yaml#admission_rules` | Admission needs exact subject identity, an exact revision or digest, the target class, target-class authority and an explicit decision record. `candidate_generation_is_not_admission`. Self-admission without target-class authority is forbidden. |
| `semantics/lifecycle.yaml` | Profile lifecycle `candidate → admitted → published → resolvable → superseded`. A membership change requires a new version. |
| `docs/adr/` + `docs/adr/README.md` | The decision record. The index is a flat `- ADR-NNN: Title` list plus a count sentence. |
| Highest `docs/semantic-foundation/vX.Y.Z/` | The release record. `make validate` checks the ledgers against the highest version directory, **whether or not it is admitted**. |
| `docs/PROJECTION_PUBLICATION.md`, ADR-021 | Consumer bundle, verification and trusted replay. |

## Rungs (the order is fixed)

| Rung | Who moves it | What changes |
| --- | --- | --- |
| Candidate | agent | Overlays and evidence on a candidate branch. Nothing under `semantics/` on `main`. |
| REGISTERED | agent, on an admission branch from freshly fetched `main` | Every surface in `registration-surfaces.md`, with the digest cascade rebound. |
| RELEASED_CANDIDATE | agent | Successor release directory with status `ADDITIVE SUCCESSOR CANDIDATE`. `make validate check test` passes. The subject is closed (`subject-closure.md`). |
| ADMITTED | **owner only** | The owner gives an explicit decision for the exact subject. The agent then writes the ADR that records it, flips the release status lines, bumps the ADR count and index, regenerates `HASHES.sha256`, and the PR merges to `main`. |
| DOWNSTREAM_USABLE | agent, post-merge | Real projection and composition PASS at the `main` revision, independently verified. Consumers then bundle, verify and replay. |

## The precedent to copy: ADR-025 / commit `c6ee11d`

v3.28.0 was admitted by one ADR and one commit that touched no `semantics/` file. That commit:

- added `docs/adr/ADR-025-…md`. Its `**Status:** Accepted for semantic-foundation v3.28.0 …` line names the owner's instruction, its session and the PR. Its subject table pins the release, the approved `semantics/` tree hash, the qualified candidate commit and the target class. It records the admitted definitions, accepted limitations, evidence relied on, and what admission does not establish;
- appended `- ADR-025: …` to `docs/adr/README.md` and bumped its count;
- flipped `MANIFEST.md`, `README.md` and `RELEASE_VALIDATION.md` from `ADDITIVE SUCCESSOR CANDIDATE` to `**ADMITTED ADDITIVE SUCCESSOR** (ADR-025, <date>)`;
- updated the "accepted ADRs" count and regenerated `HASHES.sha256`.

ADR-026 shows the opposite case: a candidate release whose ADR says it "does not admit itself".

## Release status line

`release_status` reads the first line of a release `README.md` that starts with `Status:` or `Release status:` (any case). Accepted forms:

| Form | Example on `main` | Result |
| --- | --- | --- |
| Bold label that is `admitted` alone or `admitted <kind> successor` (kind `additive`, `corrective`, `registry-only` or `replacement`), any case; any other suffix fails closed | `Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-025, 2026-11-08).`, `Release status: **admitted additive successor** (ADR-042, 2026-11-21).` | `ADMITTED` |
| Line naming `candidate` | `Status: **ADDITIVE SUCCESSOR CANDIDATE**`, `**REPLACEMENT CANDIDATE / RELEASE-READY**` | `CANDIDATE` |
| Line naming `not admitted`, `unadmitted`, `pending`, `awaiting`, `withdrawn`, `superseded`, `draft` or `not accepted` | `Status: **NOT ADMITTED**` | `NOT_ADMITTED` |

Anything else fails closed: a status line that matches none of these, an admitted label contradicted on the same line by a not-admitted word (quoted words and code spans aside), or a README with no status line raises `InputError`, which every script reports as `UNRESOLVED`. A caller choosing an admitted base never skips such a release to fall back to an older one. A missing README is `MISSING`.

## Admission evidence (`l9.projection-admission-evidence/v1`)

`scripts/verify_admission_evidence.py` produces this record, and the checker requires it for ADMITTED. The status line and an `Accepted` ADR only *nominate* a release. Each field below must bind:

| Field | How it is established |
| --- | --- |
| `admission_release` | A release on main with the ADMITTED status line and an ADR that accepts exactly that version, not a candidate of it |
| `admission_commit` | The oldest commit on main's first-parent mainline whose release README carries the ADMITTED status line. For a pull request, squashed or merged, that is the commit that lands it: the PR's own commits were never on `main`, and the ADR takes effect when the PR merges. The release directory and the ADR must be unedited on the mainline after it, and the full SC-008 inventory must verify at that commit. |
| `adr` | Existed and accepted the version **at the admission commit**: its status line accepts exactly that version and does not call itself a candidate, pending, withdrawn or self-denying. It is listed in the ADR index there, hashed by the release at its bytes, and unedited or not removed on main since. |
| `admitted_semantics_tree` | The first 40-hex value in the ADR's `Approved semantic tree` row. It must equal `git rev-parse <admission_commit>:semantics`. |
| `candidate_revision` | Further 40-hex commits in that row. Each one that resolves must carry the approved tree. |
| `target_authority_class` | The `Target class (and authority)` row **starts with** "Canonical global semantics". A row that only mentions it, such as "NOT canonical global semantics", is rejected. |
| `authorized_decision_ref` | A governed session id, a `Quantum-L9/<repo>#<n>` reference, or a GitHub pull-request or issue URL, in the status paragraph or target row. An arbitrary URL is not one. |
| `decision_scope` | Every subject identity the release *introduced* is named inside the ADR's **Admitted definitions** block. A mention elsewhere (evidence, limitations, an exclusion) does not count. "Introduced" means absent or different at the predecessor state: the admission commit of the highest *admitted* lower release, so an unadmitted candidate in between cannot absorb introductions. The predecessor directory's last commit is used only when no lower release was ever admitted. Ledger content changes count. Dependency records do not count; closure covers those. A composition is covered by the projection profile it composes only when both are introduced together. A schema is covered by its artifact id, its output id, or its profile's covering names. |
| `subject_digest` | The canonical-JSON digest of the subject's records at the admission commit |

Once admitted, a subject stays ADMITTED only while its records **and its dependencies** are unchanged on main and at HEAD. The dependencies are a projection's source files, its schema and forbidden-criterion definitions; a composition's projection profile and that profile's dependencies; a contract's source invariants; and a term's parent and detailed model. Drift in any of them is reported under `changed_*_since_admission` as a `dep:` key.

### What evidence cannot prove

Parsing a record cannot show that its author held authority. Evidence binds a decision record to an exact subject, tree, release and commit, and rejects every detached, late, edited or forged variant the tests construct. Whether a real owner decided is still a human fact. Quote it, never infer it.

Releases before v3.28.0 predate this record shape. Identities unchanged since v3.28.0 are admitted through ADR-025's approved tree, which covers them. ADR-025 does not need to name them, because v3.28.0 did not introduce them.

## After the merge: evidence delivery and activation (successors)

Founder decision, 2026-12-20, after v3.62.0: the owner decides once, for an exact subject. Everything after that decision is mechanical. Three states are kept apart, and no tool reports one as another.

| State | True when | Who can see it |
| --- | --- | --- |
| **Effective** | The decision packet is on main: the admission pull request merged. | Git alone |
| **Evidence-ready** | `admission_runtime.evaluate_release` returns `ADMITTED`: read live, or replayed offline from `docs/semantic-foundation/admission-evidence/<version>.json`. | A reader with a GitHub token at once; every other reader once the envelope is on main |
| **Activated** | A consumer's currency basis is that release. | The consumer, through `check_admission_closure.admitted_head` |

Proof of a merge cannot exist before the merge, so there is always a gap between effective and evidence-ready for readers without a token. In that gap the release is `UNRESOLVED` with failure `evidence_pending`. It is never `ADMITTED`, never a candidate, and never skipped.

What closes the gap, with no person in the loop:

1. The push that lands the admission runs `verify_released.py --since BEFORE --capture-missing DIR --require-evidence --corroborate`. It verifies the release live, takes every release already settled on main as it is, and writes the new envelope. An `ADMITTED` release with neither an envelope in the tree nor a capture from this run is `evidence_delivery: INCOMPLETE`, exit 3.
2. The `deliver-evidence` job runs `deliver_evidence.py`. It opens, or finds, the one pull request on branch `admission-evidence/<version>` that adds exactly that envelope, and puts it in the merge queue. Re-running is safe: evidence already on main is `DELIVERED`, the branch and pull request are reused, and bytes that differ from what main or the branch holds are `REFUSED`, never overwritten.
3. The evidence pull request's own run replays the envelope offline and corroborates it against GitHub (`--corroborate`): `ADMITTED` both ways, the same owner record and merge, the same set of records, the same owner comment and pull request facts. `deliver_evidence.py --guard` fails an evidence branch that changes anything else.
4. When the envelope lands, every reader verifies the release offline and consumers activate it.

An envelope is evidence, never authority. Its digests prove its bodies are intact. They do not prove GitHub served them, and a release whose envelope is in the tree is verified from it alone, so corroboration is the only check of origin. Never merge an evidence pull request whose corroboration did not pass, whoever opened it.

Operational closure is a fourth state, after *activated*: every consumer has reconciled its committed bundles to the release and its modes load. `check_admission_closure.py --require activated --consumer NAME=CHECKOUT` reads that from the consumer's own reconcile report and verifiers (`OPERATIONALLY_ACTIVATED`). Until then the admission is admitted and not operationally closed. The `notify-consumers` job of `projection-admission-tests.yml` sends `l9-semantic-authority-updated` to each consumer on the push after which no release is waiting for evidence; the consumer's drift workflows already listen for it. CI only notifies and detects: an agent regenerates and publishes in the consumer (operator decision 2026-11-21, no bot pull requests).

What consumers do in the gap: `admitted_head(repo, main)` returns the newest evidence-ready release (`release`, its admission `commit`, its approved `subject_commit`) and lists the releases waiting above it in `activation_pending`. A consumer whose inputs did not change stays valid on that release and reports the pending one. It never reports the pending release as admitted and never reports the older one as the newest. A newer release that is unresolved for any other reason blocks, as before. `strict=True` blocks on a pending release too.

If delivery fails, the admission is still effective and nothing downstream has activated it. Fix the cause the job names and re-run it; do not hand-write an envelope. The capture is the run's `admission-evidence` artifact.

## What an agent must never do

- Write `Accepted`, flip a status line to ADMITTED, or fill a decider reference without the owner's explicit decision in the conversation or on GitHub. A gate passing is evidence. It is not a decision.
- Add or edit the ADR after the status flip, or edit it later. Either breaks the historical proof by design.
- Edit a historical release directory. Each release is immutable once cut, so changes go in a successor directory.
- Replace, rename, number or remove a decision packet on main. The one exception is a packet that never took effect (`ineffective_decision`), replaced once with `materialize_packet.py`.
- Weaken, skip or move `packet_gate.py` out of `make check` in a change that also brings a decision packet. A pull request runs its own copy of the gate, so a change to the gate lands on its own, with its own review.
- Ask the owner to record a decision on a merged pull request. It belongs on the open pull request that will add the packet, before the merge.
- Edit an admitted profile in place. RC-028, RC-030 and RC-032 pin some profiles and schemas by canonical-JSON digest, and `membership_change_requires_new_version`. A changed meaning is `@N+1`.
- Delete a declared constraint to turn `unknown` into `pass`. Prove equivalence or implement the criterion, and let the owner choose.
- Treat a verified consumer bundle as admission. `PROJECTION_PUBLICATION.md` says it is "verified, not admitted".
- Write, edit or re-encode an admission evidence envelope by hand, or merge one that was not corroborated against GitHub. Capture it with `verify_released.py --capture-missing`.
- Report a release whose evidence is pending as admitted, or resolve "the latest admitted release" by skipping one that is unresolved. Use `admitted_head`.
