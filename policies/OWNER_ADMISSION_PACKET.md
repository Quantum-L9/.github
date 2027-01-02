# Owner admission packet

Status: BLOCKED

> The coordinates below are for 4.1.0. Once 4.2.0 is on `main` they no longer
> match `policies/ORG_INVARIANTS.yaml`, and an admission signed over them would be
> refused. Recompute the source commit and the payload digest from the merged
> 4.2.0 commit before signing.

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
- The default-branch gate (`.github/workflows/policy-provenance.yml:43-59`,
  job "Require an admitted default-branch release") currently exits 1 earlier
  than the owner check, with `org-policy-release: unverified` /
  `org-policy-detail: signature was not verified` (main job 148571934647). That
  is the Sigstore step: `verify_release.py:336-338` returns before the
  admission is read when `gh attestation verify` fails. The release step sets
  no `GH_TOKEN`, which is the probable cause; it is a separate, pre-existing
  defect that this packet does not fix.
- Run locally with an authenticated `gh`, the same command exits 1 later, with
  `org-policy-release: rejected` / `owner admission signature was not verified`
  (`verify_release.py:163-164`). Owner admission does not clear the gate until
  the default-branch Sigstore step also passes.

## Minimum owner action

The source commit above is pre-selected as a candidate. Choosing the commit to
sign is the owner's decision; if the owner chooses another, every value below
changes with it.

1. Add a trust entry to `policies/admission-trust.yaml`. The verifier reads
   `keys` and selects the entry whose `principal` equals the admission's
   `principal` (`verify_release.py:122-131`, `326-331`). Each entry needs both
   fields:

   ```yaml
   keys:
     - principal: <owner principal string, chosen by the owner>
       public_key: <raw 32-byte Ed25519 public key, standard base64>
   ```

2. Sign, with that key's Ed25519 private key, exactly these bytes
   (`canonical_admission`, `verify_release.py:67-75`). Each line ends with a
   single `\n`, including the last; there is no other whitespace:

   ```text
   namespace=quantum-l9.org-policy-admission
   admitted=true
   subject_commit=ec3f5c6734530a3a90438a80827ebd8edd876734
   subject_path=policies/ORG_INVARIANTS.yaml
   subject_sha256=fdb3a6d45af46f237470671b57873557301f1261679d67c352cda5a81661b59c
   ```

   Any Ed25519 implementation that produces a raw 64-byte signature over those
   bytes works; the verifier checks it with `Ed25519PublicKey.verify`
   (`verify_release.py:78-94`). The signing tool is the owner's choice. Encode
   the signature as standard base64.

3. In a later commit, so that the source commit is a strict ancestor of the
   commit that carries it (`verify_release.py:278-303`), add
   `policies/ADMISSION.yaml` with these fields (`verify_release.py:108-121`):

   ```yaml
   admitted: true            # YAML boolean, not a string
   subject_commit: ec3f5c6734530a3a90438a80827ebd8edd876734
   subject_sha256: fdb3a6d45af46f237470671b57873557301f1261679d67c352cda5a81661b59c
   principal: <the same principal as the trust entry>
   signature: <base64 signature from step 2>
   ```

   `authority` text, if present, is ignored (`verify_release.py:104-107`).
   Verification also requires that `policies/ORG_INVARIANTS.yaml` in the
   checkout and at the source commit both hash to `subject_sha256`
   (`verify_release.py:297-300`), and that `cryptography` is installed
   (`verify_release.py:80-86`).

There is no separate "authorize" step: the signature in `ADMISSION.yaml`,
checked against the trust entry, is the authorization.

Do not add a test key. Do not treat a Sigstore provenance attestation as
admission. Run `policies/verify_release.py --subject policies/ORG_INVARIANTS.yaml`
after the admission commit. Admission becomes true only when that verifier
succeeds on the default branch.

The owner obligation in prose is recorded in `policies/DECISION_RECORD.md`
("Still required of the owner"). This packet supplies the concrete
coordinates for it and does not restate that section.

## Release

The immutable release stays BLOCKED until verification succeeds. Do not publish
an unsigned release and call it verified. The owner merges. This packet does
not merge.
