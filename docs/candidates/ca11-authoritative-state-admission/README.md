# CA11 admission packet: four authoritative-state fixture profiles

> **SUPERSEDED (2026-12-19).** The v3.60.1 candidate this packet describes can no longer be admitted and
> was removed from this branch: main has since recorded v3.61.0 and v3.62.0, and the four digests below
> are those of l9-conformance `58215d23`, whose profiles bound a State fixture set State no longer
> declares. The current candidate is v3.62.1, described in
> [`../g8-authoritative-state-admission-v3.62.1/README.md`](../g8-authoritative-state-admission-v3.62.1/README.md).
> Everything below is kept as the record of the earlier packet and binds nothing on this head.

Status: **packet, not admitted, not to be merged by an agent.**

> **MERGE HOLD.** The four `admitted_profiles` entries are already in `semantics/projection_profiles.yaml` on this
> branch, and every required check is green. `verify_released.py` treats v3.60.1 `NOT_ADMITTED (missing_packet)`
> as a pending candidate (exit 0), and GitHub requires no approval. The entries cannot be moved off this branch:
> that would change the subject. The hold is therefore mechanical: this pull request is kept a **draft**, and
> GitHub refuses to merge or enqueue a draft (F-416-1, F-416-7). Mark it ready for review only when both of these
> are on it; **do not merge this pull request until then:**
>
> 1. the owner-authored GitHub record (a comment on this pull request) carrying exactly
>    `ADMIT-SUBJECT v3.60.1 b6ad9992cb48a79583a6cc87c0274ae03428a545 sha256:6ff49c594c7a57cadb4a9f60ae197bc1a385cf46b34731fa7a83e09eb2319cf5 verify=PASS`;
> 2. the decision commit: `docs/semantic-foundation/v3.60.1/admission-decision.json` citing that record, the
>    ADR, the status flip and the regenerated hashes, with the `semantics/` tree still `b6ad9992`.
>
> `verify=PASS` is earned only when `check_admission_closure.py --require released` reaches
> `RELEASED_CANDIDATE` on the head being admitted. It does not today: the verdict is `REGISTERED`, held there only
> by the pre-existing release-sequence gap (see "Closure check with CI evidence" below). Until that rerun shows
> `RELEASED_CANDIDATE`, the owner line above cannot truthfully be written. Merging without both items puts
> unadmitted entries into the ledger that the factory ACTIVATE reads, with no decision record (L9-ADMISSION-001).

This pull request is the Foundation admission candidate that operator order CA11 asked for ("prepare the
Foundation admission packet as a push-only PR to Quantum-L9/.github … do not merge"). It completes steps 4 and 5
of the G8 plan (`docs/candidates/g8-consolidated-admission/README.md` §6) and stops before AUTHORIZE. No tool
in this packet admits or signs anything. Admission is the owner's decision on the exact subject below
(L9-ADMISSION-001), and the merge of this pull request carries it.

## Subjects

Owned by `Quantum-L9/l9-conformance` and read at `58215d23bd9f1fcfba8cdd0a445e8709d809b2aa` (main when STATE-06
ran). Each digest is sha256 of the file bytes at that revision; `ops/admit-profiles.py` computed them and
`sha256sum` on the checked-out files reproduced them independently.

| Profile | Class | `distribution_path` at `58215d23` | Digest |
| --- | --- | --- | --- |
| `l9.fixture-profile/authoritative-state-core@1` | core | `l9_conformance/catalog/fixture-profile-authoritative-state-core-1.yaml` | `sha256:f7bb8d7cddee87379607610fe9d8e4f6958bbfa74cff6dc467f887254ec85737` |
| `l9.fixture-profile/authoritative-state-capability@1` | capability | `l9_conformance/catalog/fixture-profile-authoritative-state-capability-1.yaml` | `sha256:e5cff395b237f408e91c70866ffb3b0db6a0678a56abf1fad56a07d1e9b11869` |
| `l9.fixture-profile/authoritative-state-runtime@1` | runtime | `l9_conformance/catalog/fixture-profile-authoritative-state-runtime-1.yaml` | `sha256:cdd05004afb84e90adba8db76037655b2259902b1a8cb8b1f356edb43ce379b4` |
| `l9.fixture-profile/authoritative-state-adapter@1` | adapter | `l9_conformance/catalog/fixture-profile-authoritative-state-adapter-1.yaml` | `sha256:43dbf28c328c40db9c87340ee4389005e5f8c9d4ee71bba3836c8d4e1a7bb31f` |

Scope, from the compiler's birth requirements: `product_kind: node`, `archetype_ref:
l9.node-archetype/authoritative-state@1`. All four bodies record `unresolved: []` at `58215d23`, which closes
the eight Unknowns of the G8 pack §3.

## Revisions

| Input | Repository | Revision |
| --- | --- | --- |
| Foundation base (this branch) | `Quantum-L9/.github` | `56e0bb2570e32f45c9df3828348212e1e48f4dcd` (main) |
| Admission tool | `Quantum-L9/.github` `ops/admit-profiles.py` | at the base above |
| Profile catalog | `Quantum-L9/l9-conformance` | `58215d23bd9f1fcfba8cdd0a445e8709d809b2aa` |
| Semantic compiler (`birth-closure`) | `Quantum-L9/l9-semantic-compiler-engine` | `d57b7f894edcb101d80bafeb78f0e52aa2b36c21` |
| Newborn product | `Quantum-L9/l9-state` | `97c3df0e3b20dbfaf573b801496204bb7e52ccaa` |
| Birth requirements | `evidence/birth-requirements.json` | sha256 `878ee4fdecfef227653e91b0170dbde9a427f5aca51ef592b7e33190fa5567b3` (equal to STATE-06's) |
| Admitted base the subject is discovered against | `Quantum-L9/.github` | `a30491ef6619ab0b2d629d494e86c475b3e0ff59` (v3.60.0, ADMITTED) |

## Admission checker output (re-run read-only)

The inputs are the same as in `.github/workflows/profile-admission.yml`. `birth-closure --target-binding
l9.binding/python-gate-node@1 --source-revision 97c3df0e…` ran on the State checkout with the pinned compiler and
exited 0 (`closure_compiled`). The catalog checkout sat beside it in `$RUNNER_TEMP/admission/`.

- `ops/admit-profiles.py check --catalog-revision 58215d23…` exited 0 with `status: admissible`, `gaps: []`
  and `present: []`, and read `catalog_index: l9_conformance/catalog/INDEX.yaml`. The identity, catalog,
  digest, shape, membership, specified and immutable checks hold for all four profiles.
  Output: [`evidence/check-58215d23.json`](evidence/check-58215d23.json).
- `ops/admit-profiles.py apply --catalog-revision 58215d23… --write-result` exited 0 with `status: proposed`
  and `release: v3.60.1`. The semantic validator passed on the resulting tree. Output:
  [`evidence/apply-58215d23.json`](evidence/apply-58215d23.json). (`--write-result` writes `admission.json`;
  a byte-identical copy named `admission-result.json` was removed, F-416-6.)
- Subject discovery (`.claude/skills/l9-projection-admission/scripts/discover_admission_subject.py --checkout .
  --write-subject`) exited 0 with `status: pass`. It found base `a30491ef` (v3.60.0), admission subject
  `source_classes: [conformance_profiles]`, revision `source_classes:conformance_profiles`, no required
  dependency and no unclassified change. The declaration
  ([`evidence/subject.json`](evidence/subject.json)) passes `--declared` with exit 0:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).

## Closure check at the candidate commit

`check_admission_closure.py --checkout . --subject evidence/subject.json --require released`, run at candidate
commit `e7594b03` (the packet's first commit), exited 2 with verdict `REGISTERED`. Output:
[`evidence/closure-released-e7594b03.json`](evidence/closure-released-e7594b03.json).

That output is **superseded as a commit binding** (F-416-4): it names head `e7594b03` and main `56e0bb25`, and
later commits on this branch change only `docs/candidates/**`. Its `semantics/` tree `b6ad9992` is still the
candidate's, so the subject facts below stand, but it is not evidence for any later head. The owner's
`verify=PASS` needs the rerun on the final head against the main the merge targets (see below).

- Subject digest: `sha256:6ff49c594c7a57cadb4a9f60ae197bc1a385cf46b34731fa7a83e09eb2319cf5`.
- Candidate `semantics/` tree: `b6ad9992cb48a79583a6cc87c0274ae03428a545`. The packet's documentation commits
  leave it unchanged.
- Admitted base `semantics/` tree: `2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01` (v3.60.0).
- Local validation: `pass`. v3.60.1 is `NOT_ADMITTED (missing_packet)`, as intended.
- Unresolved obligations `ci_verification` and `ci_suite:l9-projection-admission`: no `--ci-evidence` was
  supplied at `e7594b03`. Both are satisfied by the rerun below.
- Release gap, **pre-existing and not caused by this packet**: "docs/semantic-foundation on main holds non-version
  entries ['admission-evidence']". `docs/semantic-foundation/admission-evidence/` (v3.57.0–v3.60.0 JSON) is on
  main at `56e0bb25`, so the gap reports the same thing on main and on HEAD. Resolving it means changing either
  that directory or the closure check's release-directory rule. That is Foundation tooling outside this packet,
  so it is not changed here. Until it is resolved, `--require released` cannot reach `RELEASED_CANDIDATE` for any
  successor.

## Closure check with CI evidence (head `7939e359`)

The same command, with `--ci-evidence`, was rerun at head `7939e35929248b4401c2b8e96dd2aaac58c00ec5` against
`origin/main` `56e0bb2570e32f45c9df3828348212e1e48f4dcd` (main had not moved):

```
check_admission_closure.py --checkout . --subject evidence/subject.json --require released \
  --main-ref origin/main --ci-evidence <envelope for run 49379396281 attempt 1>
```

It exited 1 with verdict **`REGISTERED`** and `unresolved_obligations: []`. The full output is not committed:
it binds head `7939e359`, which the commit adding this section supersedes; the facts it established are below.

- `ci_verification`: **satisfied**. Run `49379396281` attempt 1 (`pull_request`, Core `org-ci.yml` at
  `CORE_SHA` `4c40e4094c4545775efb8f29db2c07f249f7d73a`, blob `abbcf3e3…`, on l9-ci-core main), job
  `Analyze (central Core)` `151973623050`, tested merge `14957ee720be35866331d4fe804567d4ba4a9af5` with parents
  `[56e0bb25, 7939e359]` and tree `378b9f1f…`.
- `ci_suite:l9-projection-admission`: **satisfied** by Core receipt artifact `16806510655`
  (`l9-core-analyze-receipt-49379396281-1-org-semgrep`, `l9.core-analyze-receipt/v4`, completeness `unscoped`,
  297 expected = 297 collected, passed; archive sha256 `48de4efc…`, equal to the artifact's `digest`).
- Local validation (`validate-semantics.py`, `make check`): pass. Registration: pass. Release inventory: pass
  (195 hashed, 139 semantic files).
- Subject digest `sha256:6ff49c594c7a57cadb4a9f60ae197bc1a385cf46b34731fa7a83e09eb2319cf5`, unchanged.
- **Still failing: the release sequence (F-416-3).** `release.gaps` is exactly
  `docs/semantic-foundation on main holds non-version entries ['admission-evidence']` and the same on HEAD
  (`check_admission_closure.py` `release_sequence`, the `VERSION_DIR` rule at lines 1785-1788). This is the only
  gate between this packet and `RELEASED_CANDIDATE`. It is pre-existing on main and is not changed in this pull
  request.

The `--ci-evidence` envelope (`l9.projection-admission-ci-evidence/v1`, sha256 `a018a5b2…`, about 2.2 MB)
grouped GitHub REST bodies verbatim: the run attempt, its jobs, the Analyze job log, l9-ci-core `org-ci.yml`
at `CORE_SHA` and `compare/CORE_SHA...main`, the tested merge commit, and the receipt artifact record with its
zip. It is not committed: it binds head `7939e359`, and the commit that adds this section moves the head, so
on the new head it would read as another revision. Every record it held is named above and can be fetched again
from run `49379396281`.

The owner's `verify=PASS` needs this rerun on the exact head being admitted, with that head's own Core run and
envelope.

## The precise change the operator would apply

These files were produced by `apply` and are carried verbatim in this pull request:

1. `semantics/projection_profiles.yaml`: four entries appended to
   `source_classes.conformance_profiles.admitted_profiles` (the table above).
2. `docs/semantic-foundation/v3.60.1/{MANIFEST.md,README.md,RELEASE_VALIDATION.md,HASHES.sha256}`: the successor
   release record, status `ADDITIVE SUCCESSOR CANDIDATE`, cut by `apply` as patch+1 of v3.60.0.

What remains is the operator's alone (l9-projection-admission stages 6-7):

- **AUTHORIZE.** Create an owner-authored GitHub record carrying exactly `ADMIT-SUBJECT v3.60.1 <semantics tree>
  sha256:<subject digest> verify=PASS`. The tree is the `semantics/` tree of this pull request's candidate
  commit; the PR body states it for the published head.
- **ADMIT.** Add the AdmissionDecisionPacket `docs/semantic-foundation/v3.60.1/admission-decision.json` that
  cites that record, write the ADR in the ADR-025 shape, flip the status lines, regenerate hashes, and merge
  through the operator's path. No agent writes the decision packet, the ADR or the status flip, and no agent
  merges this pull request.

## Not changed here (recorded, unchanged)

- The admitted `l9.fixture-profile/core@1` keeps `distribution_path: catalog/fixture-profile-core-1.yaml`. That
  path does not exist at packaged l9-conformance revisions (G8 pack §7, #347 Q6). Correcting it would redefine an
  admitted entry, so it is a separate subject.
- The downstream steps after admission are owned elsewhere: State `conformance.profile_refs` (l9-state #55,
  held), the factory pins (l9-repo-template) and the compiler re-grade (G8 pack §6 step 7).
- `#344`, the earlier registration attempt with refused digests, is superseded by this `apply` output (G8 pack
  §5).

## Follow-ups (not blocking this packet; documentation only)

- **Compiler binds only `candidate_not_admitted` (F-416-4).** `l9-semantic-compiler-engine`
  `src/l9_semantic_compiler/product/compiler.py:1808` sets `_PROFILE_AUTHORITY_STATUS = "candidate_not_admitted"`
  and `:1871` accepts only that status. Recording these profiles as admitted downstream needs an engine change.
- **l9-conformance status flip after ADMIT (F-416-4).** At `58215d23` the four bodies carry `status: candidate`,
  `lifecycle_stage: candidate`, `publication.admitted: false`, and `INDEX.yaml` marks them candidate.
  `admit-profiles.py` does not check these fields. The owner flips them after ADMIT; any byte change there gives
  new digests, so it is a later subject, not an edit to this one.
- **Selector/key mismatch, pre-existing (F-416-6).** The Foundation stage selectors read `$.published_profiles`
  (`semantics/projection_profiles.yaml:722-726, 914, 1118, 1157`), but the class carries only `admitted_profiles`
  (`:109`), so no projection observes the new entries. Path roots also differ: admitted `core@1` uses
  `catalog/fixture-profile-core-1.yaml` (`:113`), the new entries use `l9_conformance/catalog/…`. Both belong to
  a separate Foundation subject.
- **Release-sequence gate (F-416-3).** Owned by open pull request #423, which exempts the sanctioned store
  `runtime.EVIDENCE_DIR` (`admission-evidence/`) in `release_sequence`. This packet does not duplicate that hunk.
  After #423 lands, rerun the closure check here on the final head; only then can `verify=PASS` be written.

## Admission order with concurrent candidates (F-416-2, decided)

#416 (v3.60.1), #425 (v3.61.0) and #429 (v3.62.0) each cut their release over v3.60.0 and hash main's
`semantics/projection_profiles.yaml`, so any two merged together fail SC-008. Decision: the candidates merge in
the order their owner ADMIT records land, one at a time. Every candidate still open when another merges is
re-cut on the merged predecessor before its own ADMIT: a new version above the merged release, `MANIFEST.md` and
`HASHES.sha256` regenerated against the merged tree, and `validate-semantics.py` passing on it. This packet is
held as a draft, so if #425 or #429 merges first, the v3.60.1 record here is re-cut, and the subject digest and
ADMIT line above are recomputed, before the owner admits it.

## Authority

This is evidence and a prepared candidate for an owner decision. It grants no admission, publication, merge or
execution authority.
