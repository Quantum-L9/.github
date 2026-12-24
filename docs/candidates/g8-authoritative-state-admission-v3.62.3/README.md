# G8 admission candidate: four authoritative-state fixture profiles (v3.62.3)

Status: **candidate, not admitted. Do not merge without the owner's ADMIT-SUBJECT record.** This pull
request stays a draft until that record and the decision packet are on it. Nothing in this directory
admits or signs anything.

This is the re-cut of the candidate #416 carried as v3.60.1 and then v3.62.1. `main` recorded its own
v3.62.1 (#431, `l9-feedback-gateway`) and v3.62.2 (#442, `l9-command-center`), so that number was
taken (F-416-8). `main` `a30754a6` was merged into the branch, main's records were kept byte for byte,
and `ops/admit-profiles.py apply` cut the next release on the merged tree.

## Release coordinates

| Item | Value |
| --- | --- |
| Candidate release | v3.62.3, `docs/semantic-foundation/v3.62.3/` (`ADDITIVE SUCCESSOR CANDIDATE`) |
| Immediate predecessor (release record) | v3.62.2 on `main` `a30754a60427402fd13bb99114f862acbf783a09`, unchanged |
| Highest admitted release | v3.62.0 (decision merge `218057b03a76f7af51cf51f5cc647831b1de772e`, approved subject `d16b0a6f`) |
| Candidate `semantics/` tree | `cd0942cb1747f42593b2be6dbbc96cd372b2d7e8` |
| Only `semantics/` change against `main` | `semantics/projection_profiles.yaml`: four entries under `source_classes.conformance_profiles.admitted_profiles` (sha256 of the file `df53d9da…`, main's is `3d307c69…`) |

## Subjects

Owned by `Quantum-L9/l9-conformance`, read at `7115e2e743843178f2960d9e819123d96ed16fde`
(l9-conformance#36). Each digest was computed by `ops/admit-profiles.py` from the file bytes.

| Profile | Class | Digest |
| --- | --- | --- |
| `l9.fixture-profile/authoritative-state-core@1` | core | `sha256:fc94cd8e4eb7e2df70b76855b8e8f6618e65f16e7c086dcce68f9d6d1cf2f4bf` |
| `l9.fixture-profile/authoritative-state-capability@1` | capability | `sha256:b587bf15af621baaecc8e10be7efa58de781bafa36679a743287a05438a090e4` |
| `l9.fixture-profile/authoritative-state-runtime@1` | runtime | `sha256:a9ef89c0ab5e645dd8b965e43f0de613893404a5f9b99615983dfba1857f557e` |
| `l9.fixture-profile/authoritative-state-adapter@1` | adapter | `sha256:695340a81a5c5aeb86974140b1d0e87f76fde13147e20923215c12b0629d47a1` |

`distribution_path` is `l9_conformance/catalog/fixture-profile-authoritative-state-<class>-1.yaml`.

Checked on 2026-12-24:

- l9-conformance `main` is `f7d144a9f7147a61c45e2c4b269fb2b5620bf7ef`. `git diff 7115e2e f7d144a --
  l9_conformance/catalog` is empty, and `sha256sum` of the four files at `f7d144a` gives the four
  digests above.
- Each profile binds State's fixture set at l9-state `b0da926f` (`fixtures/conformance/STATE_FIXTURE_CASES.yaml`,
  sha256 `c15f7c65…`; `invariants.yaml`, sha256 `f6fc5abb…`). l9-state `main` is now
  `3dedde16c91026d2265746195bcc0208eda5fd4c`; both files hash to the same values there, and
  `product-topology.yaml` still declares `fixture_case_refs` digest `sha256:c15f7c65…`. The profiles
  name an older State revision, but the bytes they bind are the ones State declares today.
- UNKNOWN: the l9-conformance and compiler revisions the factory pins today
  (`l9-repo-template` `scripts/birth-runner/*.pin.json`) were not read; that repository was not
  available to this run. `evidence/birth-requirements.json` is the file compiled by
  `l9-semantic-compiler-engine` `2b50c319` from l9-state `b0da926f` (sha256 `3c80adeb…`); it was not
  recompiled against State `3dedde16`.

## The subject, as measured today

Discovery measures from the highest admitted release, v3.62.0. `main` also carries v3.62.1 and
v3.62.2, both `NOT_ADMITTED (missing_packet)`; their decisions are #443 and #445. So the subject of
v3.62.3 is, today:

- `canonical_sources`: `l9.source/repository-registry@1` (what v3.62.1 and v3.62.2 changed);
- `source_classes`: `conformance_profiles` (this candidate), declared as a revision.

The five identities the earlier packet named (`l9.source/receipt-catalog@1`, `l9.source/ir-catalog@1`,
`l9.source/binding-catalog@1`, `l9.source/vocabulary@1`, `law_ir.schema.yaml`) are admitted with
v3.61.0 and v3.62.0 and are no longer in the subject (F-416-9).

| Admitted base | Subject | Subject digest (`admission_runtime.derive_subject`) |
| --- | --- | --- |
| v3.62.0 (today) | `repository-registry@1` + `conformance_profiles` | `sha256:089435ec4bdd6e875e671b02f5397d658a11b8d01c506c2ebd827045958224a8` |
| v3.62.2 (projection: after #443 and #445, if they change no `semantics/`) | `conformance_profiles` only | `sha256:a6e8a3292d4c7fd42ff331b78608b7001ad635aab40bcb2c102b4985a1550a04` |

[`evidence/runtime-subject.json`](evidence/runtime-subject.json). The second row is a projection, not
a measurement: it is not a line to sign.

## Hold order

Decided order of the open Foundation candidates:

v3.62.1 (#443) → v3.62.2 (#445) → **v3.62.3 (this pull request)** → v3.63.0 (#437) → v3.64.0 (#444)
→ v3.65.0 (#450) → v3.66.0 (#451) → v3.67.0 (#452).

- This candidate waits behind the decisions on v3.62.1 and v3.62.2. Once they are admitted, discovery
  and `derive_subject` are re-run and the owner line is derived from that measurement. Admitting
  v3.62.3 before them would admit their registry changes with it (the first row above).
- This candidate must be decided before #437. It contains nothing of #437 or of the candidates after
  it; #437 and its successors are cut above v3.62.3 and re-measured once it lands.
- If any other release lands on `main` first, this candidate is re-measured: `main` merged in, the
  record re-cut above main's highest release, and every digest here recomputed.

## Owner line

The line has the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.62.3 <semantics tree> sha256:<subject digest> verify=PASS
```

Measured today (admitted base v3.62.0) it would read
`ADMIT-SUBJECT v3.62.3 cd0942cb1747f42593b2be6dbbc96cd372b2d7e8 sha256:089435ec4bdd6e875e671b02f5397d658a11b8d01c506c2ebd827045958224a8 verify=PASS`.
Two things stand between that text and a line the owner can truthfully post:

1. the hold order: after v3.62.1 and v3.62.2 are admitted the digest is re-derived (the projection
   above shows the expected value; the runtime's own result decides);
2. `verify=PASS` needs `check_admission_closure.py --require released` to reach `RELEASED_CANDIDATE`
   on the head being admitted, with CI evidence for that head. It reports `REGISTERED` today (below).

It is quoted so it can be checked. It is not a decision.

## Inputs

| Input | Revision |
| --- | --- |
| Foundation base | `Quantum-L9/.github` main `a30754a60427402fd13bb99114f862acbf783a09` |
| Profile catalog | `Quantum-L9/l9-conformance` `7115e2e743843178f2960d9e819123d96ed16fde` |
| Compiler (`birth-closure`) | `Quantum-L9/l9-semantic-compiler-engine` `2b50c3192256eceb3f5a3a8b67383f38a268e6c2` (0.22.1) |
| Newborn product | `Quantum-L9/l9-state` `b0da926f336e45747c9ecd8de116b5b6b3f1d734` |
| Birth requirements | `evidence/birth-requirements.json`, sha256 `3c80adeb0302314c078de7a751b0c7434a6ccf7e0b74947c3ed81a8194266841` |

## Tool output

All run on the merged tree (`main` `a30754a6` merged at `f7ccfffa`).

- `ops/admit-profiles.py check --catalog-revision 7115e2e7…`: exit 0, `status: admissible`, `gaps: []`,
  `present: []`, four admissible. [`evidence/check-7115e2e7.json`](evidence/check-7115e2e7.json)
- `ops/admit-profiles.py apply --catalog-revision 7115e2e7… --write-result`: exit 0, `status: proposed`,
  `release: v3.62.3`. [`evidence/apply-7115e2e7.json`](evidence/apply-7115e2e7.json). The ledger bytes
  it wrote are identical to the ones the branch carried before the merge.
- `scripts/validate-semantics.py`: `PASS semantic-foundation closure`, including `SC-008 release v3.62.3`.
- `discover_admission_subject.py --write-subject`: exit 0, `status: pass`, admitted base v3.62.0
  (`218057b0`), no gap, no required dependency, no unclassified change.
  [`evidence/subject.json`](evidence/subject.json), [`evidence/discovery.json`](evidence/discovery.json).
  `--declared` exits 0 with `scope.declared_already_admitted: []`:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).
- `check_admission_closure.py --require released` on the working tree: exit 2, verdict `REGISTERED`.
  Registration has no gap; `release.status` is `pass` (inventory 197 hashed files, 140 semantic files);
  `release.sequence.status` is `pass` with `new_releases: ["v3.62.3"]` over main's open candidate
  v3.62.2; local validation passes (`validate-semantics.py`, `make check`). The only unresolved
  obligations are `ci_verification` and `ci_suite:l9-projection-admission`: no CI evidence was supplied.
  [`evidence/closure-released-worktree.json`](evidence/closure-released-worktree.json). That output is
  bound to the tree it ran on (HEAD `f7ccfffa` plus the uncommitted re-cut), not to any later head.
  The rung `RELEASED_CANDIDATE` is not reached until the run is repeated with `--ci-evidence` for the
  head being admitted.

## What admission unlocks, and what it does not

- The factory's ACTIVATE stage runs conformance only against profiles this ledger admits
  (`.github/workflows/profile-admission.yml`). With these four admitted, l9.state's four required
  classes (core, capability, runtime, adapter) each have an admitted profile.
- l9-state can then set `conformance.profile_refs` (its `product-topology.yaml` keeps it empty and
  records `STATE_CONFORMANCE_PROFILE` as waiting for an owner-admitted profile), and the compiler can
  recompile State and re-grade G8 (step 7 of `docs/candidates/g8-consolidated-admission/README.md` §6).
- Not unlocked by this admission, recorded so nobody assumes it:
  - the compiler accepts only `candidate_not_admitted` profile authority
    (`l9-semantic-compiler-engine` main `d2488487`, `src/l9_semantic_compiler/product/compiler.py:1824,1887`);
    recording the profiles as admitted downstream needs an engine change;
  - the four bodies in l9-conformance still say `status: candidate` and `publication.admitted: false`
    (main `f7d144a9`). Flipping them changes their bytes and digests, so it is a later subject;
  - the stage selectors read `$.published_profiles` (`semantics/projection_profiles.yaml:522-524,
    547-551, 722-724`) while the class carries `admitted_profiles` (`:109`), so no projection observes
    the entries. That is a separate Foundation subject (F-416-5).

## Authority

This is evidence and a prepared candidate for an owner decision. It grants no admission, publication,
merge or execution authority. Admission is the owner's decision on the exact subject (L9-ADMISSION-001).
