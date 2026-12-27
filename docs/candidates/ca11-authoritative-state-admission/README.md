# CA11 admission packet: four authoritative-state fixture profiles (superseded)

Status: **superseded record. It describes no subject on this branch and asks for no decision.**

Operator order CA11 asked for the Foundation admission packet for the four fixture profiles `l9.state`
requires, as a push-only pull request that is not merged. This directory was that packet for the first
cut, v3.60.1, measured on `.github` `56e0bb2` with the profile digests of l9-conformance `58215d23`.

That candidate no longer exists:

- `docs/semantic-foundation/v3.60.1/` was removed from the branch on 2026-12-19; `main` has since
  recorded v3.61.0, v3.62.0, v3.62.1 and v3.62.2.
- its four digests are not the ones in the ledger; l9-conformance `7115e2e` re-pinned the profiles to
  State's current fixture set.
- its owner line named v3.60.1, a `semantics/` tree and a subject digest that are on no head. It has
  been removed from this file so that nobody signs it.

The current candidate is **v3.62.3**, described in
[`../g8-authoritative-state-admission-v3.62.3/README.md`](../g8-authoritative-state-admission-v3.62.3/README.md):
its release coordinates, subject, hold order and evidence are there.

The files under [`evidence/`](evidence/) are kept as the record of the v3.60.1 run
(`check-58215d23.json`, `apply-58215d23.json`, `birth-requirements.json`, `subject.json`,
`subject-declared-closure.json`, `closure-released-e7594b03.json`). They are bound to that run and are
evidence for nothing on this head.

## Authority

This directory grants no admission, publication, merge or execution authority.
