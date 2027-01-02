# Organization-policy candidate, not an admission

Campaign `L9-ORG-AUTHORITY-CUTOVER-2026-11-18-v1`, lane A.

`semantics/authority_model.yaml` at `00500268eb24de29a5e647a447d6f992d609f6f5` requires an explicit decision record and does not define its schema. `docs/PROJECTION_PUBLICATION.md` and candidate ADR-021 say the same. This file records the candidate. It does not admit the policy.

## Owner directory

Source names `Quantum-L9/.github` as the global governance owner and does not name a subdirectory. The authorized campaign contract names the existing `policies/` concern, preferred path `policies/ORG_INVARIANTS.yaml`. The scout found no `L9-ORG` or org-invariants file on this pin, so that path is a first file rather than an extension of an existing body.

## Predecessor

`Quantum-L9/Cursor-Governance` `ORG_INVARIANTS.yaml` policy `4.0.0` at `59c0b3e0fae7418c67b7e3be76c4e3f412ad49dd`.

## Candidate digests

| Path | SHA-256 |
| --- | --- |
| `policies/ORG_INVARIANTS.yaml` | `fdb3a6d45af46f237470671b57873557301f1261679d67c352cda5a81661b59c` |
| `policies/ASSERTION_TYPES.yaml` | `c9fe11f8886ba5851e6497131f8984d4628008d780bfa2f77529ec759566aa93` |
| `policies/org-invariants.schema.json` | `ba69d5712d893dce7b43229e88a2656465949c3bbbb01ab6a45f12e0f6ca5832` |
| `policies/POLICY_RELEASE.schema.yaml` | `6256b1f82710c0b48220a18b4f1346b263576dfb51c7991dcdda6be7d8b11094` |

## Reasoned delta from 4.0.0 to 4.1.0

- Canonical repository and path are `Quantum-L9/.github` and `policies/ORG_INVARIANTS.yaml`.
- `L9-ORG-005` excludes the source repository `.github` from the consumer-mirror rule.
- Protected paths name the policy artifacts in this repository. `CANONICAL_LAW.md` stays Cursor operating law and is not an organization-policy path.
- `L9-CTRL-005` names the live required check `Analyze (central Core)`. Enforcement state stays `unenforced`.
- `L9-CTRL-006` and `L9-CTRL-007` require authenticated owner authorization. They do not require a second human. Platform branch protection is unchanged.
- Preserved intent records `historical_Cursor_Governance_was_canonical_through_4_0_0`.

## Reasoned delta from 4.1.0 to 4.2.0

This section is the current candidate. The digest table and the delta above describe 4.1.0.

| Path | SHA-256 |
| --- | --- |
| `policies/ORG_INVARIANTS.yaml` (4.2.0) | `5ca3cf8893b20a73070abc70464686ac883e685f1ee6319986cc0177234c4371` |

The other three files in the table above are unchanged.

- `L9-ORG-013` admitted a bypass only as break-glass: at most PT4H, linked to an incident, held by `break-glass-admins`. The live organization ruleset 21895545 carries `OrganizationAdmin` with `bypass_mode: always`, and the founder decided on 2026-12-22 to keep it. No exemption can cover that, because `exemption_policy.critical_invariants_exemptible` is `false`.
- `bypass_policy.standing_entries` is new and holds one entry, `SBE-001`, for that ruleset, actor type and mode. `L9-ORG-013` names the list as its only exception. Any standing bypass that is not listed stays denied.
- The entry is for the operator only: the organization founder, acting in person (operator instruction 2026-12-24, "bypass only for operator"). `permitted_human` says so. It permits no other organization administrator, and no agent, App or automation, including one that acts through the operator's own account or session. `agent_use: forbidden`, `agent_may_bypass: false` and the `coding_agent` entry in `forbidden_actors` are unchanged.
- That limit is policy, not platform-enforced. The recorded actor is `OrganizationAdmin`, as live carries it, and GitHub applies it to every organization administrator account. GitHub also cannot tell an agent that uses the operator's account from the operator. The policy says both.
- What would make part of it platform-enforced: GitHub's REST reference for organization rulesets (`https://docs.github.com/en/rest/orgs/rules`, read 2026-12-24) lists the `bypass_actors` `actor_type` values `Integration`, `OrganizationAdmin`, `RepositoryRole`, `Team`, `DeployKey` and `User`, with `actor_id` required for `User`. Replacing the `OrganizationAdmin` actor, here and live, with a `User` actor for the operator's account, or with a team that holds only the operator, would stop other administrators. Neither is recorded or created here; this was read from the documentation and not tried against the API. It is a later owner decision, and it changes `SBE-001`. No actor type separates the operator from an agent on the operator's account.
- GitHub's bypass covers every rule of the ruleset, its pull-request rule included. The entry permits a merge without the check, not a direct push, which `change_control` still forbids.
- `bypass_policy` `default`, `maximum_duration` and `authorized_actor_groups`, and `exemption_policy`, are unchanged. The `authorized_bypass` assertion still evaluates break-glass bypasses only.

- The same pull request adds the entry to `rulesets/l9-canonical-ci-required.json` (`bypass_actors`), so the recorded ruleset and the policy change together. Without `SBE-001` that record must carry no bypass actor.
- Order: Quantum-L9/.github#441 merges first. It makes `scripts/verify-pack.sh` admit a recorded bypass actor only when `standing_entries` lists it for that file, and runs the script in `make validate`. Before #441, `scripts/verify-pack.sh` on `main` requires an empty bypass set and would fail on this entry.
- Live, read on 2026-12-24 through `GET /repos/Quantum-L9/.github/rulesets/21895545`: the entry is already on ruleset 21895545, which has had no required workflow and no required check since 2026-12-21. A second organization ruleset, 30371789 (`L9 Core CI required on .github`, created 2026-12-23), requires `Analyze (central Core)` on this repository with no bypass actor. `SBE-001` does not name it, so on `.github` an administrator cannot merge past that check today.

Merging this version is the owner's act under `L9-ORG-007`. This file records the proposal, not the authorization.

## Still required of the owner

The release schema now requires a signature reference and an in-toto attestation reference, and both flags are const true. A reference is not verification. `policy-provenance.yml` can ask GitHub Sigstore to sign the policy bytes. That job records provenance only. Release verification exits 1 unless the signer ref is `refs/heads/main` and `policies/ADMISSION.yaml` carries an Ed25519 signature by a raw public key listed in `policies/admission-trust.yaml`. That trust file is empty. An authority string is not admission. This file does not supply the owner signature.

The signed commit and the admission commit are different. The owner signs the immutable policy source commit. `ADMISSION.yaml` is committed afterwards. Verification checks the signature against that source commit, then proves the source is a strict ancestor of the checkout and that the policy bytes are unchanged. A signature over the checkout HEAD is not a release, because committing the admission changes the commit that signature would have to name.
