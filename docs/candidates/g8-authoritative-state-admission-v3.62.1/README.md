# G8 admission candidate: four authoritative-state fixture profiles (v3.62.1)

Status: **candidate, not admitted. Do not merge without the owner's ADMIT-SUBJECT record.**

Supersedes the candidate in #416 (v3.60.1). That candidate is stale twice: it was cut against
`.github` `56e0bb2` (main has since recorded v3.61.0 and v3.62.0), and its four digests are those of
l9-conformance `58215d23`, whose profiles bound State's fixture set at an older revision.

## Subjects

Owned by `Quantum-L9/l9-conformance`, read at main `7115e2e743843178f2960d9e819123d96ed16fde`
(l9-conformance#36). Each digest was computed by `ops/admit-profiles.py` from the file bytes.

| Profile | Class | Digest |
| --- | --- | --- |
| `l9.fixture-profile/authoritative-state-core@1` | core | `sha256:fc94cd8e4eb7e2df70b76855b8e8f6618e65f16e7c086dcce68f9d6d1cf2f4bf` |
| `l9.fixture-profile/authoritative-state-capability@1` | capability | `sha256:b587bf15af621baaecc8e10be7efa58de781bafa36679a743287a05438a090e4` |
| `l9.fixture-profile/authoritative-state-runtime@1` | runtime | `sha256:a9ef89c0ab5e645dd8b965e43f0de613893404a5f9b99615983dfba1857f557e` |
| `l9.fixture-profile/authoritative-state-adapter@1` | adapter | `sha256:695340a81a5c5aeb86974140b1d0e87f76fde13147e20923215c12b0629d47a1` |

`distribution_path` is `l9_conformance/catalog/fixture-profile-authoritative-state-<class>-1.yaml`.
The profiles bind State's fixture set at l9-state main `b0da926f336e45747c9ecd8de116b5b6b3f1d734`
(`fixtures/conformance/STATE_FIXTURE_CASES.yaml`, sha256 `c15f7c65…`), the digest State's own
`product-topology.yaml` declares.

## Inputs

| Input | Revision |
| --- | --- |
| Foundation base | `Quantum-L9/.github` main `c63d2f29eb40a94693f3b99f8b11e0cbe89eb2d6` |
| Profile catalog | `Quantum-L9/l9-conformance` `7115e2e743843178f2960d9e819123d96ed16fde` |
| Compiler (`birth-closure`) | `Quantum-L9/l9-semantic-compiler-engine` `2b50c3192256eceb3f5a3a8b67383f38a268e6c2` (the factory pin, 0.22.1) |
| Newborn product | `Quantum-L9/l9-state` `b0da926f336e45747c9ecd8de116b5b6b3f1d734` |
| Birth requirements | `evidence/birth-requirements.json`, sha256 `3c80adeb0302314c078de7a751b0c7434a6ccf7e0b74947c3ed81a8194266841` |

## Tool output

- `ops/admit-profiles.py check --catalog-revision 7115e2e7…`: exit 0, `status: admissible`, `gaps: []`,
  `present: []`, four admissible. [`evidence/check-7115e2e7.json`](evidence/check-7115e2e7.json)
- `ops/admit-profiles.py apply --catalog-revision 7115e2e7… --write-result`: exit 0, `status: proposed`,
  `release: v3.62.1`. [`evidence/apply-7115e2e7.json`](evidence/apply-7115e2e7.json)
- `scripts/validate-semantics.py`: `PASS semantic-foundation closure`.
- `discover_admission_subject.py --write-subject`: exit 0, `status: pass`, no gap, no required
  dependency, no unclassified change. [`evidence/subject.json`](evidence/subject.json);
  `--declared` exits 0: [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json)
- `check_admission_closure.py --require released` on the working tree: exit 2, verdict `REGISTERED`.
  Registration, release and local validation pass. The only unresolved obligations are
  `ci_verification` and `ci_suite:l9-projection-admission`: no CI evidence exists before this branch
  has a pull-request run. [`evidence/closure-released-worktree.json`](evidence/closure-released-worktree.json).
  This output is bound to the working tree it ran on, not to any later head.

## Owner decision needed before this can be admitted

The last admitted release is v3.60.0 (`a30491ef`). Main also carries v3.61.0 (#425) and v3.62.0
(#429), both `NOT_ADMITTED (missing_packet)`. Discovery measures from the admitted base, so this
candidate's subject is not only `source_classes:conformance_profiles`: it also names what v3.61.0 and
v3.62.0 introduced (`l9.source/receipt-catalog@1`, `l9.source/ir-catalog@1`,
`l9.source/binding-catalog@1`, `l9.source/vocabulary@1`, `law_ir.schema.yaml`). Admitting v3.62.1
admits that whole tree. The owner chooses one:

1. admit v3.61.0 and v3.62.0 first, then this candidate is re-cut against the new admitted base and
   names the four profiles only; or
2. admit v3.62.1 as one subject covering all three releases.

Nothing here decides that. No tool in this packet admits or signs anything.
