# Reboot-based kernel maintenance runbook

This is an operator checklist, not an executable upgrade script. Adapt and
approve it for the actual distribution, package family and workload before use.

## 1. Scope and vendor review

Record affected assets, owner, environment, business dependency, priority and
change ID. Consult the current [Ubuntu Security Notices](https://ubuntu.com/security/notices)
for the relevant issue, release, kernel family and fixed **package** version.
Do not transfer upstream numeric thresholds directly to vendor-backported
packages. This repository deliberately includes no fixed-version/CVE matrix.

Review the exact intended kernel image package/version, repositories, signing,
architecture, GA/HWE/OEM family, installed metapackage/dependency behavior,
Secure Boot, DKMS/out-of-tree modules, storage and network drivers. Record that
review outside the JSON gate; setting an approval boolean is not the review.

## 2. Establish recovery and the maintenance window

Confirm owners, approved downtime, communications, escalation contact and
console/out-of-band access independent of normal SSH. Verify a recent,
appropriate backup and a workload-relevant restore rehearsal. Define recovery
time, recovery point and who can authorize restoration.

Decide whether a hypervisor snapshot is appropriate; coordinate consistency and
retention with workload owners. It does not replace backups by itself. Preserve
the reviewed previous boot option and required modules/packages until the
change is accepted; do not auto-remove old kernels during the same canary.
Confirm /boot and root filesystem capacity using the actual package plan.

## 3. Capture the baseline

Collect running kernel, boot ID, target package status/version, package database
health, reboot-marker observation, failed units and workload health. Suitable
read-only source commands include `uname -r`, reading
`/proc/sys/kernel/random/boot_id`, package queries and `dpkg --audit`.

Interpret exit codes and errors, not just empty stdout. A failed systemd call
is unknown service health, not zero failed services. An absent package's query
failure is not an installed package. A path that could not be inspected is not
a confirmed absent reboot marker. Application health requires workload-specific
smoke checks and owner-defined acceptance, not merely an active systemd unit.

Convert only verified observations into before evidence. Retain original output
and host/capture provenance in restricted storage, then run the offline preflight.
Any `hold` stops the workflow until resolved/reviewed; a pass still needs approval.

## 4. Execute one canary outside this tool

Select a representative, authorized canary. Drain/fail over workloads only under
their approved procedure, then use the distribution-supported package workflow
and reviewed package plan. This repo intentionally supplies no generic install
or reboot command. Watch for dependency changes and service restarts as well
as the kernel itself; Ubuntu's [update documentation](https://ubuntu.com/server/docs/how-to/software/automatic-updates/)
describes that updates can require service/application handling.

Reboot only in the approved window after prerequisite checks, using the approved
console/access and escalation path. Package installation success is not proof
the intended kernel is running. A temporary mitigation or livepatch-only change
is a separate procedure with different acceptance criteria.

## 5. Verify after boot

Capture a fresh after snapshot and run offline verification against the original
baseline/plan. Check changed boot ID, exact running kernel and installed target
package, package database, reboot marker, services, storage/network and workload
acceptance. This gate only checks the fields in its schema; storage/network and
workload-specific validation must have separate evidence.

A missing reboot marker alone is insufficient. Canonical documents that
[Livepatch reboot notices can be managed differently](https://ubuntu.com/security/livepatch/docs/client/explanation/architecture/reboot-marker-suppression/).
Livepatch state is not discovered by this tool. Livepatch-only maintenance is
outside this reboot-based workflow; do not forge a boot ID to make it pass.

## 6. Observe, approve and progress by wave

Hold the canary for an owner-approved observation period and compare relevant
workload metrics/logs. Record explicit owner sign-off before starting the next
small wave. The tool neither sets an observation duration nor promotes fleets.

Repeat baseline, preflight, execution and post-checks per host. Keep failure
domains separated and stop the wave on a kernel/package mismatch, boot/access
failure, package issue, missing evidence or workload regression. Do not fill
unknown values with healthy defaults just to satisfy a gate.

## 7. Close and retain evidence

Record hosts completed/held/recovered, remaining actions, vendor reference,
package plan, approvals, timestamps, health evidence and owner acceptance.
Remove temporary mitigations or snapshots only through separately reviewed
cleanup. Update the asset/change record and redact evidence before sharing.
