# Recovered `conformance-system@2` candidate patch (FND-D10), evidence only

Status: **HELD**. Not applied. FND-D10 is pending the operator's decision (option A recommended,
not chosen). Committed for durability only (CTO directive M-DIR-ALL-19), on lane FND-L10.

`fnd-r4b-csv2.patch.gz.b64` is the base64 text of `fnd-r4b-csv2.patch.gz`, byte-for-byte as relayed
by the Foundation CTO (master M-ASN-FND-12).

| Artifact | sha256 |
|---|---|
| `fnd-r4b-csv2.patch.gz` (15,770 bytes) | `572a5f54c963d34512f43a909569bb741a31504b46c9f447ca67a81b57febb42` |
| unzipped `fnd-r4b-csv2.patch` | `6c3104d42aaae52d5cc661d0564829908ebe966ab4643bc6971a555c311db40f` |
| `fnd-r4b-csv2.patch.gz.b64` (this directory) | `c2441a2755c76131657a1af1225c441bddb8fed3a27dc3a769ebe80554b38bb9` |

The patch holds 6 commits against `.github` main `8dfbd788`, touching 8 files under `semantics/`,
`scripts/validate-semantics.py` and `docs/candidates/conformance-system-v2/`. Expected subject
digest `sha256:260c2385123249e11dd2beaa7c76e7d2cb4ad13d3d139ba1eed0e95419ceea75`.

Verified so far: both hashes above, and `git apply --check` at `8dfbd788` exits 0. Not yet run:
`git am` (refused for a swarm child by the coding-agent binding gate), the 8/8 build at the
compiler pin, the negative mutations, and the subject digest.

```bash
base64 -d fnd-r4b-csv2.patch.gz.b64 > fnd-r4b-csv2.patch.gz
sha256sum fnd-r4b-csv2.patch.gz          # 572a5f54…eb42
gunzip -c fnd-r4b-csv2.patch.gz | sha256sum   # 6c3104d4…b40f
```
