Yes. This simplifies the target architecture considerably.

The Auditor should be a **first-class, PR-producing agent**, just like the Coding Agent, but with a fundamentally different authorized write surface.

I found the exact instruction in the current CTO launch prompt that needs to go. It explicitly requires the Auditor to commit failing tests directly to the builder's branch and forbids it from opening its own PR. It also separately prohibits publication.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



That is the wrong ownership boundary for what you're building.

The Auditor should own the correctness criteria. The Coding Agent should own the implementation. **Neither agent should write directly into the other's branch.**

## **1. The Auditor owns its own stacked PR**

Separate ownership. Native GitHub dependency. Independent verification.

The Auditor should:

1. Bootstrap through the standard Claude Code Setup and SessionStart.
2. Register its Auditor role and activate `/auditor`.
3. Invoke the projection-bound PR Audit skill.
4. Audit the assigned PR at its exact SHA.
5. Create its own branch from the audited revision.
6. Implement executable correctness criteria for confirmed findings.
7. Demonstrate that those criteria fail against the defective implementation.
8. Publish its own stacked PR targeting the builder's branch through the sanctioned publication mechanism.
9. Report the audit PR and verdict to the CTO.

No patches passed around in transcripts. No direct pushes into builder branches. No manual reconstruction of tests from prose. No special Auditor bootstrap.

The audit PR's description explains the findings, but its committed tests are the executable deliverable.

This is also a natural realization of ADR-043, which explicitly identifies auditor-authored correctness criteria as a separate governing contribution.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



## **2. The remediation cycle becomes natural GitHub operations**

**Coding Agent**

Publishes implementation PR

**Auditor**

Publishes stacked PR with proven failing tests

**Coding Agent**

Repairs implementation on its own branch

**Auditor**

Refreshes its branch and verifies the combined result

**CTO**

Integrates the Auditor PR under existing authorization

**Auditor**

Issues verdict on the resulting builder PR head

**CTO**

Processes implementation PR for integration

One important design detail: the Auditor PR is **expected to be red initially**. That is evidence of successful defect reproduction, not failed Auditor work.

The Coding Agent tests its implementation against the Auditor's criteria without modifying them. Once the combined result passes, the CTO can integrate the tests, subject to existing merge authorization.

This avoids introducing an exception that permits merging red PRs.

## **3. Retire the legacy exceptions rather than build around them**

I found several provisions in the current CTO protocol that explicitly preserve the old workflow:

| Current provision                 | Replacement                                                     |
| --------------------------------- | --------------------------------------------------------------- |
| `one_pr_per_lane`                 | One implementation PR per lane; separate audit contribution PRs |
| `auditor_patch_route`             | Native stacked PR publication                                   |
| `publisher_owns_its_pr` exception | Remove shared branch ownership exception                        |
| One-writer-at-a-time handoff      | Independent agent branches                                      |
| Auditor publication prohibition   | Scoped publication of verification contributions                |
| Test preservation checks          | Retain existing protection mechanisms                           |
| Embedded auditing methodology     | Delegate to bound PR Audit skill                                |

These old instructions appear in both the operating protocol and agent launch prompts.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+1



The existing `session_role.py` and `coding_agent_binding_gate.py` already contain Auditor authorship tracking, test-write restrictions and protection against builders modifying auditor-authored criteria. Reuse those mechanisms.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+1



**This should be a simplification campaign, not another layer of governance.**

## **4. Slim the CTO launch prompt**

Your intuition is correct: once the skill and publication workflow are properly realized, the CTO should only need to commission the Auditor.

Conceptually, the replacement launch prompt should be this small:

You are the independent Auditor commissioned by CTO session {cto_session}.

Bootstrap through the standard L9 agent bootstrap, register and verify your Auditor commission, activate /auditor, and invoke the canonical l9-pr-audit skill using its swarm-auditor profile.

Execute all assigned audits through the bound skill. Own and publish your verification contributions through the sanctioned PR lifecycle, targeting the implementation branch under audit.

Never modify product implementation, directly write to the producer's branch, weaken correctness criteria, audit your own implementation, or exercise merge authority.

Consume audit assignments and report evidence, verdicts, questions and blockers through the existing CTO reporting protocol.

The existing launch renderer should preserve the mandatory registration, commission attestation and reporting mechanics.

Everything about how to audit, what to inspect, how to establish correctness, how to publish criteria and how to verify remediation belongs to the bound skill and its existing enforcement machinery.

## **5. The final ownership model**

| Component                      | Owns                                                   |
| ------------------------------ | ------------------------------------------------------ |
| Semantic Foundation            | What independent auditing means                        |
| `/auditor`                     | Runtime projection binding                             |
| `l9-pr-audit`                  | Complete audit execution lifecycle                     |
| Standard agent bootstrap       | Environment provisioning                               |
| Standard publication machinery | PR lifecycle                                           |
| Coding Agent                   | Product implementation                                 |
| CTO                            | Commissioning, coordination and authorized integration |

No new agent skill. No new bootstrap. No new orchestration engine. No parallel publication system.

## **6. Revised implementation scope**

I would compress our earlier four-stage campaign into three changes:

**A — Make the bound PR Audit skill complete.** Bind both projections, consolidate all audit intelligence into the skill, and extend its swarm profile to own the verification-contribution lifecycle while preserving its read-only assessment phase.

**B — Normalize the Auditor's agent lifecycle.** Standard bootstrap, independent branches, stacked PRs, intentionally failing criteria, protected test ownership and standard publication. Verify that existing hooks and CI policies support this without bypasses.

**C — Slim the CTO.** Replace the Auditor launch prompt with skill delegation and delete all superseded shared-branch, patch-transfer and duplicated audit instructions from the protocol.

I would defer the additional telemetry, differential auditing and intelligence-harvesting extensions until this clean lifecycle works.

The architectural principle you've identified is bigger than the immediate annoyance:

**The Auditor is a producer of correctness criteria, not an editor of somebody else's work.**

Once that becomes true operationally, you get the full leverage of GitHub's existing primitives—branch isolation, commit provenance, PR review, CI, dependency tracking and ownership—without having to reconstruct them inside the CTO protocol.

The CTO should consume the Auditor, not contain it.

*Verification boundary:* I confirmed the legacy instructions and existing role protections in the repository sources. I have not executed the publication pipeline or validated the stacked-PR workflow against live hooks. The installed GAR skill loader remains unavailable. The proposed integration order deliberately preserves existing merge authorization, and no repository changes have been made.
