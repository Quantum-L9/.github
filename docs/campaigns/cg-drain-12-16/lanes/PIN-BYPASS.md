# Lane PIN-BYPASS — the repo-birth App bypasses default-branch rulesets

Campaign `cg-drain-12-16`. Assigned by CTO ASSIGN PIN-BYPASS (P0).

## Order

Founder, 2026-12-17 4:00 PM EST, as relayed by the CTO: "pin updates must use
zero CI minutes and zero wait."

The binding engine commits pins straight to each default branch with a CI-skip
commit message (l9-ci-core #680, lane PIN-DIRECT). It writes as the GitHub App
**repo-birth**: App ID `4831302`, bot `repo-birth[bot]`, user `324978374`.

This lane lets that App, and only that App, write to protected default
branches. The bypass entry is
`{actor_id: 4831302, actor_type: Integration, bypass_mode: always}`. No person
and no other App is added.

**Scope:** with `bypass_mode: always`, the App's CI-skip commits bypass every
required check, the merge queue and the pull-request rule on every default
branch in the organization.

## Census (2026-12-17, read-only)

- **Repository rulesets.** Core's settings engine
  (`l9-ci-core tools/l9_settings/engine.py`) reconciles them from
  `settings/repos/*.yml` in this repository. Only four repositories are
  declared. Rulesets are matched by name, and an undeclared one is left alone.
- **Organization rulesets** are declared in `rulesets/` and applied by
  `scripts/apply-rulesets.sh` (`make apply-rulesets`), not by the settings
  engine.

| Repository | Ruleset | Name | State | Before this lane |
|---|---|---|---|---|
| every non-archived repository except `.github` | 21895545 (org) | L9 canonical CI required | active | `rulesets/l9-canonical-ci-required.json` had `bypass_actors: []`; live had OrganizationAdmin |
| `.github` | 29021788 | merge-que | active | not declared |
| Cursor-Governance | 20855699 | main-protection | active | declared; refused on drift (live changed 2026-12-17T18:57:33Z, after observed.at 2026-12-12T01:58:35Z) |
| l9-ci-core | 27801869 | main-protection | active | not declared |
| l9-repo-template | none active of its own | — | — | only the org ruleset applies |

Each of the four declared repositories also has a disabled
"Code Quality Copilot review" ruleset, which is unchanged.

`l9-ci-core docs/release/rulesets/core-main-protection.json` ("Core main
protection") is not live: live is 27801869 `main-protection`. The engine does
not apply that file.

## Rulings (CTO)

- **(a)** The org bypass goes on `rulesets/l9-canonical-ci-required.json` in
  this PR. After merge the Founder runs `make apply-rulesets` with
  `DRY_RUN=0`.
- **(b)** Keep the live OrganizationAdmin entry in that file.
- **(c)** Declare 29021788 and 27801869 exactly as live, plus the App, and
  re-observe Cursor-Governance 20855699.
- **(d)** The App is repo-birth, ID 4831302.

## What re-observing Cursor-Governance adopts

Live `main-protection` changed at 2026-12-17T18:57:33Z. Re-observing declares
live, which is weaker than what FND-L8 declared:

| Field | FND-L8 declaration | Live, now declared |
|---|---|---|
| `pull_request.required_review_thread_resolution` | true | false |
| `pull_request.require_extra_approval_for_unattributed_changes` | true | false |
| `required_status_checks.strict_required_status_checks_policy` | true | false |
| `merge_queue` | 15 build, 1..30 merge, 2 min wait, 40 min timeout | 20 build, 0..20 merge, 1 min wait, 60 min timeout |

The alternative is to keep FND-L8's values and refresh `observed.at` only.
settings-apply would then write them back over live.

## Evidence

- A read-only `l9_settings plan` (Core main `08701bd`) against live, with the
  new declarations: each of the three repository rulesets differs only in
  `bypass_actors` (the App added). There is no drift and no other change.
- With the old declarations, every other declared setting of `.github`,
  Cursor-Governance and l9-ci-core matched live.
- `make repo-validate`: exit 0, 82 PASS, semantic-foundation closure.
- `ops/validate-settings.py`: 0 errors and 9 CONFLICT lines, the same 9 as on
  main (report-only).

## After merge

1. The Founder runs `DRY_RUN=0 make apply-rulesets` (org ruleset 21895545).
2. Run settings-apply (l9-repo-template `settings-apply.yml`) with
   `dry_run: false` for `.github`, Cursor-Governance and l9-ci-core.
3. Read `bypass_actors` back on 21895545, 29021788, 20855699 and 27801869.

## Not covered

The other ~55 repositories have no settings declaration. A repository-level
default-branch ruleset of theirs, if any, gets no bypass through settings-apply.
The organization ruleset is their CI gate.

## Remediation decision (2026-12-18, audit AUD-QL9-DOTGITHUB-2026-12-18)

The same-head audit raised four P0 findings (F-428-1..4) and one P2 (F-428-5).
The remediator decided them (Cursor-Governance CANONICAL_LAW §6.2.24, law 14:
the narrowest option consistent with repository law; withdrawing what nothing
runs beats expanding policy). This section supersedes the rulings and the
after-merge steps above wherever they conflict.

| Finding | Decision | What this PR now carries |
|---|---|---|
| F-428-1 standing App bypass | **Withdrawn.** A permanent `bypass_mode: always` entry on required CI is denied by org law (`policies/ORG_INVARIANTS.yaml` L9-ORG-013; `bypass_policy`: default denied, PT4H, `break-glass-admins`). Neither a relayed order nor an agent can record the L9-ORG-007 authorization and L9-ORG-012 exemption it needs, and nothing uses the bypass yet (l9-ci-core #680 is unmerged). | No `Integration 4831302` entry in any file. |
| F-428-2 OrganizationAdmin in the org ruleset file | **Withdrawn.** The reviewed file keeps its base posture, `bypass_actors: []`. Live 21895545 is not readable from this session; if live carries OrganizationAdmin, that is drift from the file, not a reason to codify it. | `rulesets/l9-canonical-ci-required.json` is unchanged from base. |
| F-428-3 Cursor-Governance weakening | **Keep FND-L8.** The PR no longer adopts the weaker live values. | `settings/repos/Cursor-Governance.yml` is unchanged from base. |
| F-428-4 stale re-observation | **Re-observation withdrawn** with F-428-3. Live 20855699 drifted again (2026-12-18T20:50:43Z: no `merge_queue`, weaker flags). Restoring live is settings-apply's job against the base declaration; it is not done by changing this file. | No change to the declaration. |
| F-428-5 bypass set unvalidated | **Fixed.** `rulesets/README.md` states the declared bypass set (none) and `scripts/verify-pack.sh` fails on any undeclared entry. | README and verify-pack. |

Kept from the lane: `.github` ruleset 29021788 `merge-que` and l9-ci-core
ruleset 27801869 `main-protection` are declared exactly as live, with live's
empty `bypass_actors` (re-read 2026-12-18: both `[]`, rule types unchanged).

### Path to the Founder's order

Pin delivery with zero CI minutes needs, before any file grants a bypass:

1. A recorded owner authorization for the exact bypass (L9-ORG-007).
2. An org-law amendment or a scoped, expiring exemption (L9-ORG-012).
3. A narrowed bypass: at minimum excluded from `.github` and from l9-ci-core's
   `main-protection`, which guards the org-required `org-ci.yml`.
4. The declared bypass set in `rulesets/README.md` and `scripts/verify-pack.sh`
   changed in the same PR.

### After merge (replaces the steps above)

Nothing to apply for the bypass. settings-apply for `.github` and l9-ci-core
writes no change (declarations equal live). Cursor-Governance stays refused
on drift until its live ruleset is restored to the FND-L8 declaration.
