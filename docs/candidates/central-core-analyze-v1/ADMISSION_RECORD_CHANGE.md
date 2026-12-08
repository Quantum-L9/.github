# #299 admission-record commit: proposed change (not applied)

Written out on 2026-12-01 by the AUD builder (`session_013kCcgKZEFHPYF58bB9JC5X`).
It was never applied: the builder's host classifier refused the edit, because
the admission decision reached that session only as a cross-session message.
Apply it only once the operator has given his own word. See
[HANDOFF_2026-12-01.md](HANDOFF_2026-12-01.md), section 2.

It is one commit on top of `13262400b8061a8e6ab94c1393f052d25ab6efd9`. Each
edit replaces exactly one occurrence of the OLD text. Nothing under
`semantics/` changes. No tag and no GitHub release.

## Reconcile before applying

The builder's status-line wording does not match checks C3a and C3c in
[ADMISSION_RECORD_REAUDIT.md](ADMISSION_RECORD_REAUDIT.md). Those checks
encode the admitted forms the auditor measured in v3.44.0 and v3.45.0:

| File | Builder's proposed line | Form C3 accepts |
|---|---|---|
| README.md | `Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-043, 2026-12-01). Admission takes effect at the \`main\` commit that merges Quantum-L9/.github#299.` | either `Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-043, 2026-12-01).` with nothing after it, or `Release status: **admitted additive successor** (ADR-043, 2026-12-01). Admission takes effect at the \`main\` commit that merges the pull request carrying ADR-043.` |
| RELEASE_VALIDATION.md | same as README | `Release status: **admitted additive successor** (ADR-043, 2026-12-01). Admission takes effect at the \`main\` commit that merges the pull request carrying ADR-043.` |
| MANIFEST.md | `Release status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-043, 2026-12-01)` | the same, so it matches |

Read the actual v3.44.0 and v3.45.0 status lines and use exactly their
form. Then run the re-audit script. Main's parser reads the admitted label
case-insensitively, so it will read either wording as admitted (C3d). C3a and
C3c are the exact-match checks.

## 1. `docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md`

**1a.** OLD:
```
**Status:** Candidate for semantic-foundation v3.46.0. Drafted on 2026-12-01 under operator decisions D1–D5 (answered by the master CTO, operator approved "all A"), relayed to this lane by CTO session `session_017xwbxwwt3vXzKi2TLeyo2b`. Admission of v3.46.0 is the acceptance gate, and it needs the repository owner's explicit decision for the exact subject. This record does not admit itself.
```
NEW, as two paragraphs. The status paragraph must stay on one line:
```
**Status:** Accepted for semantic-foundation v3.46.0. The repository owner admitted v3.46.0 on 2026-12-01 by operator decision M15, verbatim: "Once you review and bless it as safe to merge - I APPROVE Admission!". The decision was conditional on the master CTO's review. Master CTO session `session_013kCcgLQDJ5e32dDYgTPMLB` reviewed Quantum-L9/.github#299 at `13262400b8061a8e6ab94c1393f052d25ab6efd9`, after the independent audit passed at that head, judged it safe to admit, and relayed the decision through CTO session `session_013kCcgL6oYXWxm6KFJcEUBU`. This record is the explicit decision record that `semantics/authority_model.yaml#admission_rules` requires. It takes effect when Quantum-L9/.github#299 merges into `main`, and only while the merged `semantics/` tree is the approved tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143` named below. A merge that produces a different `semantics/` tree is outside this decision.

This record was drafted on 2026-12-01 under operator decisions D1–D5 (answered by the master CTO; the operator approved "all A"), relayed to the lane by CTO session `session_017xwbxwwt3vXzKi2TLeyo2b`.
```
If the operator gives a new direct decision, replace the M15 wording, the
quotation, the session and the PR reference with his exact words, where he
gave them and that decision reference. Do this in all four places together,
so the record never cites two decisions:
- this status paragraph;
- the Deciders row (1b);
- the target class and authority row (1f);
- RELEASE_VALIDATION's "Admission state" (section 4).

**1b.** OLD:
```
**Deciders:** Pending. The repository owner of `Quantum-L9/.github` holds `target_class_authority` for canonical global semantics and has not yet decided on this subject.
```
NEW:
```
**Deciders:** The repository owner of `Quantum-L9/.github`, who holds `target_class_authority` for canonical global semantics: operator decision M15, 2026-12-01, relayed by master CTO `session_013kCcgLQDJ5e32dDYgTPMLB`.
```

**1c.** OLD:
```
| Release | Semantic Foundation **v3.46.0**, `ADDITIVE SUCCESSOR CANDIDATE` to v3.45.0. |
```
NEW:
```
| Release | Semantic Foundation **v3.46.0**, additive successor to v3.45.0. |
| Pull request | Quantum-L9/.github#299, branch `claude-code-web/jolly-edison-cvj9au`, which supersedes #286. |
```

**1d.** OLD:
```
| Approved semantic tree | None yet. Admission names the exact `semantics/` tree the owner approves. |
```
NEW:
```
| Approved semantic tree | `semantics/` tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143`. It is identical at the audited candidate commit `13262400b8061a8e6ab94c1393f052d25ab6efd9` (#299 head when the decision was given) and at #286's head `6c12bf73aa1b1707924aa32280e5034ce5ff25e6`. The admission commit changes no `semantics/` file: it adds this decision, the index entry and the v3.46.0 status lines. |
```

**1e.** OLD:
```
| Subject digest | Reported by the admission-closure tooling at the cut commit; it is recorded on the pull request, not inside the bytes it hashes. |
```
NEW:
```
| Subject digest | `sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44`, the canonical-JSON digest of the subject records below at that tree (`check_admission_closure.py` `digest(registration(...).records)`, admitted base v3.45.0 per D11). |
```

**1f.** OLD:
```
| Target class and authority | NOT YET ADMITTED. The target is canonical global semantics, decided by the owner of `Quantum-L9/.github`. |
```
NEW:
```
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. The decision is operator decision M15 on Quantum-L9/.github#299. |
| Effective revision | The `main` commit that merges #299. It is recorded on the merged pull request; it cannot be recorded inside the hashed bytes it admits. |
```

**1g.** Change the line `Proposed definitions:` to `Admitted definitions:`.
This rename is **required**: main's evidence check reads the admitted
identities from this heading (re-audit check C1f). The list under it stays
as it is.

**1h.** OLD:
```
It establishes no admission, merge, publication, deployment or execution authority. It creates no new actor or surface identity, and no consumer binding.
```
NEW:
```
It admits v3.46.0 as recorded above and nothing more. It establishes no merge, publication, deployment or execution authority: the merge stays held until the Cursor-Governance re-bind lane G28 is ready (D13). It creates no new actor or surface identity, and no consumer binding.
```

Nothing else in ADR-043 changes. D1–D13 stay word for word.

## 2. `docs/adr/README.md`

OLD: `- ADR-043: Independent Audit Law and the Auditor Execution Projection (Candidate for v3.46.0)`
NEW: `- ADR-043: Independent Audit Law and the Auditor Execution Projection`

OLD:
```
ADR-001 through ADR-042 are the accepted global semantic decisions; ADR-043 is a
candidate for v3.46.0 and is not accepted until that release is admitted. They live in this
directory because this repository owns that law.
```
NEW:
```
ADR-001 through ADR-043 are the global semantic decisions. They live in this
directory because this repository owns that law.
```

## 3. `docs/semantic-foundation/v3.46.0/README.md`

Status line: replace
`Status: **ADDITIVE SUCCESSOR CANDIDATE** (ADR-043, Candidate). Not admitted. Admission needs the repository owner's explicit decision for the exact subject.`
with the admitted form chosen under "Reconcile before applying" above.

OLD:
```
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment or execution authority.
```
NEW:
```
`Quantum-L9/.github` owns these ledgers. ADR-043 records the admission. This release grants no mutation, publication, merge, deployment or execution authority.
```

## 4. `docs/semantic-foundation/v3.46.0/RELEASE_VALIDATION.md`

Status line: replace `Status: **ADDITIVE SUCCESSOR CANDIDATE** (ADR-043, Candidate). Not admitted.`
with the admitted form chosen above.

Replace everything from `## Admission state` to the end of the file with:
```
## Admission state
Admitted by ADR-043 on 2026-12-01 under operator decision M15, verbatim: "Once you review and bless it as safe to merge - I APPROVE Admission!". The decision was conditional on the master CTO's review. Master CTO session `session_013kCcgLQDJ5e32dDYgTPMLB` reviewed Quantum-L9/.github#299 at `13262400b8061a8e6ab94c1393f052d25ab6efd9`, after the independent audit passed there, and relayed the decision. Approved `semantics/` tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143`; subject digest `sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44`. Admission takes effect at the `main` commit that merges Quantum-L9/.github#299. Downstream confirmation on `main` is a separate, later step.
```

## 5. `docs/semantic-foundation/v3.46.0/MANIFEST.md`

OLD: `Release status: **ADDITIVE SUCCESSOR CANDIDATE** (ADR-043, not admitted)`
NEW: `Release status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-043, 2026-12-01)`

OLD: `v3.46.0 adds ADR-043 with status Candidate. It does not admit itself.`
NEW: `v3.46.0 adds ADR-043, which admits it.`

The count stays at "**43** accepted ADRs", because SC-008 and the gate read it
as the ADR inventory.

## 6. `docs/candidates/auditor-execution-v1/LANE_SPEC.md` (not hashed)

Insert this immediately before the line
`## Deferred: consumer-binding rows (CTO decision, acceptance check 18, option A)`,
after open item 4, keeping one blank line before the heading:
```
5. **OPEN FINDING: audit findings that are not executable criteria (owner: operator).**
   - What happens: `L9-AUDIT-001` requires every audit finding to be an executable correctness criterion (a test). Today's audits also produced findings that are not tests, such as PR-body evidence gaps (F-298-1) and Cursor-Governance U1.
   - What it needs: after the auditor binding (G26), each such finding needs a testable form or a named exception.
   - Who decides: the operator.
6. **OPEN FINDING: verdict currency for docs-only changes and pure merges (owner: operator).**
   - What happens: under `L9-AUDIT-001`, a missing or stale verdict precludes integration. The law does not say what a docs-only change or a pure merge of `main` requires. MODE v6 carries the verdict to the new head when the trees are equal.
   - What it needs: the consumer binding must define both cases. This is design input for G26.
   - Who decides: the operator.
```

## 7. Regenerate, verify, publish

```bash
( sha256sum ./semantics/*.yaml ./docs/adr/ADR-*.md ./docs/adr/README.md; cd docs/semantic-foundation/v3.46.0 && sha256sum ./MANIFEST.md ./README.md ./RELEASE_VALIDATION.md ) | LC_ALL=C sort -k2 > docs/semantic-foundation/v3.46.0/HASHES.sha256
```

1. Run `python3 scripts/validate-semantics.py`. It must exit 0.
2. Check HASHES with `cmp`.
3. Check `semantics/` is still tree `aeb9ed2a…` and the subject digest is
   still `5a1d6909…`.
   - Immediately before the merge, also check the **merge-result**
     `semantics/` tree. First refresh main with `git fetch origin main` and
     record `M=$(git rev-parse origin/main)`. Then
     `git rev-parse "$(git merge-tree --write-tree "$M" <head>)":semantics`
     must equal `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143`. The merge must
     land on that same `$M`: if `main` moves after the check, stop and
     re-check.
   - Pin the PR head the same way: record `H=<the full head SHA used above>`
     and merge only that head. Use the organization's one merge tool,
     `stack_safe_merge.py --repo Quantum-L9/.github --pr 299 --head-sha "$H" --run`,
     which rechecks the live head and refuses if it moved. If the head
     changes, stop and re-run this check and the re-audit. A non-conflicting
     `semantics/` change on `main` would otherwise produce a different tree,
     and ADR-043 places a different tree outside the decision.
   - If the trees differ, stop the merge and return the change to the owner
     for a new decision. Then repeat the re-audit on the new merge result.
4. Run the re-audit script. On the branch, main's checker is expected to stay
   at RELEASED_CANDIDATE. ADMITTED is reachable only after the merge.
5. Publish: `l4_local.py authorize-release`, then `PR_REMEDIATE=0 make pr`, as
   separate calls. Ready line:
   `CTO-STATUS: ready-to-merge Quantum-L9/.github#299@<head> HOLD-FOR-G28 admission=ADMITTED-RECORD`.
