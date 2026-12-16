# Design and source separation

The reference operational work combined assessment, temporary mitigation,
package/kernel upgrade, VM recovery preparation, reboot, verification and
communications. Some assessment code also attempted kernel module operations.
This repository keeps the maintenance discipline but deliberately implements
only a **pure offline evidence gate** and public-safe runbooks.

No corporate script, scan result, private inventory, encrypted credential,
advisory-specific workaround or internal review note is copied. The code is a
new standalone model using synthetic labels and documentation domains.

The executable has two phases:

1. Preflight validates the plan and baseline, then reports missing approvals,
   mismatched scope, stale evidence and unhealthy/unknown state.
2. Verify rechecks preflight and compares after evidence for chronology, boot
   identity, exact intended kernel/package and post-change health.

All evidence is operator supplied. There is no host collector, package resolver,
CVE feed, cryptographic attestation, approval service, rollout executor or
metrics stack. This boundary is intentional: adding an executor would require
host identity checks, permission design, durable state and failure recovery
beyond an offline portfolio artifact.

Unknowns block rather than silently becoming empty success values. Exact
intended package equality avoids pretending that lexical/upstream version
ordering proves a vendor patch has been applied. The current 24-hour freshness
and five-minute clock-skew allowances are explicit fixed lab policy, not vendor
or compliance requirements.

This reboot-based model is independent of Ansible baseline and SSH audit:
baseline configures selected OS files, SSH audit interprets auth evidence, and
this project checks maintenance/change evidence plus manual recovery workflow.
