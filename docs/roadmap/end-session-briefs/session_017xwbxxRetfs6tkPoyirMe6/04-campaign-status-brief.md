# Campaign status brief — foundation-12-10 (Foundation CTO), 2026-12-12 11:10Z

## Merged since 2026-12-11 22:00 EST (03:00Z)
None on Quantum-L9/.github. The last merges were 00:47Z: #363 88fa4077, #377 4b14efe9, #378 e55e8e5d, which is before 22:00 EST on 12-11. All `.github` merges are the operator's.

## Activated / connected, with evidence
- Admission runtime qualified (plan M-ASN-FND-244, F01–F05). It derives the complete subject from the independently verified admitted predecessor, binds each required check to its producer, tested revision and latest outcome, ties the owner decision and packet bytes to the effective merge, and refuses a tampered or edited admitted packet with a cascade.
  - Evidence: C2 witnesses, the v3.56.0 byte-identical replay, and FND-L8's independent 17/17 + 2/2 witnesses plus 109 suite tests at #383 1d58cf64.
- Admission procedure (owner comment → lane packet commit → merge commit) rehearsed end to end. All four of v3.57.0–v3.59.0 come out ADMITTED with byte-identical owner lines.
- CI evidence for v3.57.0 is bound into the existing envelope: Core run 48920229257, artifact 16594416016, l9-ci-core 6d5e866f.
- ARCH-INTEL-RELOCK pin spec handed to CG via master. It relocks after v3.57.1 admits and clears CG #2030 / #2011.

## Open PRs (all green, CLEAN, 0 failing, 0 pending)
| PR | Head | What |
|---|---|---|
| #373 | 596564cd | runtime stack 1 |
| #381 | e660e2f0 | runtime stack 2 |
| #382 | 8f159514 | runtime stack 3 |
| #383 | 1d58cf64 | runtime stack 4 |
| #391 | 717585d3 | v3.57.0 final packet (ADR-048) |
| #385 | 4837da9d | v3.57.1 candidate |
| #396 | 5deb188a | v3.57.1 final packet (ADR-049) |
| #384 | b03b8565 | v3.58.0 candidate |
| #394 | f6de3edd | v3.58.0 final packet (ADR-050) |
| #390 | 2f895570 | v3.59.0 candidate |
| #395 | e36936ed | v3.59.0 final packet (ADR-051) |
| #397 | 14cf0c08 | ADR-051 index |
| #389 | cfd39eeb | auditor chain + RC-034 |
| #393 | 63bfa0c3 | gar@2 + planner@2 |
| #398 | 877bdf71 | v3.60.0 final packet (ADR-052) |
| #387 | 35eb1546 | CG settings re-observe |
| #392 | 456a30c4 | census dispositions |

## Blockers (owner)
- G8: l9-state#37 is unmerged at 980fc988 (owner: State CTO). After it merges, l9-conformance#26 re-pins and merges as K (owner: Conformance). Then G8 runs with `--catalog-revision K` (FND-L10, prepared).
- R4b: the patch import was refused by the classifier, and FND-D10 is open (owner: operator).

## Needs the operator (founder packet)
1. Merge the runtime stack, as merge commits: #373 → #381 → #382 → #383.
2. Admit in order. For each release: comment ADMIT-SUBJECT on the PR → the lane commits `docs/semantic-foundation/<R>/admission-decision.json` → merge with a merge commit.
   - v3.57.0 #391: `ADMIT-SUBJECT v3.57.0 436f9c6a9930bed519c2e9633514e2b4166cc8ed sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90 verify=PASS`
   - v3.57.1 #396: `ADMIT-SUBJECT v3.57.1 4c74cd0c2bba45a72c4485e274ca10513bbb6847 sha256:8acd5418c16972fdfd606c0df83aacbcc0b61a6475baaf200c645e1618df228b verify=PASS`
   - v3.58.0 #394: `ADMIT-SUBJECT v3.58.0 cc9297f35d828fbc6c72fb9b82d0f6666860541f sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac verify=PASS`
   - v3.59.0 #395, then #397: `ADMIT-SUBJECT v3.59.0 b48f67cf0998e10ce13d52e355c9774d54360db3 sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759 verify=PASS`
   - v3.60.0 #398: the line depends on R1/R2. As built (R1 ∈ {A, C}, R2 = no) it is `586dde57… / 5da19b1c…`; the other combinations are re-derived after the answer.
   - Retarget each stacked PR to main after its base merges. Lanes re-derive each digest before its comment.
3. Decide R1 (A/B/C, A rec.), R2 (yes/no, yes rec.), FND-D18 (A/B/C, A rec.), R-F05-1 (A rec.), and FND-D10 together with whether the R4b patch may be applied.
4. Merge #387 and #392 (no admission).
