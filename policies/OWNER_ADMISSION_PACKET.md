# Owner admission packet

Status: BLOCKED

This packet prepares owner admission of the merged 4.1.0 organization policy.
It does not admit the policy, and it does not add a signing key.

## Subject

| Field | Value |
| --- | --- |
| Policy path | `policies/ORG_INVARIANTS.yaml` |
| Source commit to sign | `ec3f5c6734530a3a90438a80827ebd8edd876734` |
| Payload SHA-256 | `fdb3a6d45af46f237470671b57873557301f1261679d67c352cda5a81661b59c` |
| Assertion-registry SHA-256 | `c9fe11f8886ba5851e6497131f8984d4628008d780bfa2f77529ec759566aa93` |
| Schema SHA-256 | `ba69d5712d893dce7b43229e88a2656465949c3bbbb01ab6a45f12e0f6ca5832` |
| Release-schema SHA-256 | `6256b1f82710c0b48220a18b4f1346b263576dfb51c7991dcdda6be7d8b11094` |
| Release-schema SHA-256 at source commit | `35bc73b7020e81d4cb1aee101d48e39748f270896d43d00a2fefd4065decbd2a` |
| Candidate blob | `20592d67ad9d7cfbf1105b40e73f66c8a4b7b4ef` |
| Pull request 269 merge | `e4619ffb494723f25c72c7d878798383b9e86883` |

The signed commit must be the immutable policy source. `policies/ADMISSION.yaml`
is committed afterwards, in a later commit. The source commit must be a strict
ancestor of the commit that carries the admission.

## Current trust state

- `policies/admission-trust.yaml` has `keys: []`.
- `policies/ADMISSION.yaml` is absent.
- `policies/RELEASE_RECORD.md` is absent.
- `policies/verify_release.py --subject policies/ORG_INVARIANTS.yaml` exits 1
  with `owner admission signature was not verified`.

## Minimum owner action

1. Place the raw Ed25519 public key in `policies/admission-trust.yaml`.
2. Sign source commit `ec3f5c6734530a3a90438a80827ebd8edd876734` for the
   payload digest above.
3. Authorize that exact digest.

Do not add a test key. Do not treat a Sigstore provenance attestation as
admission. After the owner signature exists, add `policies/ADMISSION.yaml` in a
later commit and run `policies/verify_release.py`. Admission becomes true only
when that verifier succeeds.

## Release

The immutable release stays BLOCKED until verification succeeds. Do not publish
an unsigned release and call it verified. The owner merges. This packet does
not merge.
