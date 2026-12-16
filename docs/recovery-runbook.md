# Stop and recovery runbook

There is no automated rollback command in this repository. Recovery can affect
availability, data consistency and the security posture; require the designated
incident/change owner and workload owner to authorize the chosen action.

## Stop criteria

Stop a canary/wave when access is lost, boot fails, expected kernel/package is
not confirmed, evidence is stale/missing, package state is broken, services fail
or workload acceptance regresses. Record the time/symptoms and prevent promotion
to the next wave. Preserve logs and evidence rather than repeatedly rerunning
an install/reboot hoping the result changes.

## Boot or access failure

Use the pre-verified console/out-of-band channel and the approved platform
recovery procedure. Inspect boot, storage, driver and network symptoms. If the
reviewed previous kernel remains available and compatible, an authorized
operator may choose the documented previous boot entry under the recovery plan.
This is not a blanket guarantee that a kernel downgrade is safe or adequate.

Returning to a previous kernel can restore availability while reintroducing an
unresolved vulnerability. Record the temporary risk, containment decision and
follow-up remediation. Never relabel that state as security remediation complete.

## Workload or data regression

Involve the service owner before reverting snapshots or restoring backups.
Consider writes performed since the backup/snapshot, external database state,
replication/failover and application consistency. Do not revert a live VM
snapshot simply because it is available; it may lose or desynchronize data.

If a restore is authorized, use the rehearsed procedure and record the actual
recovery point, downtime and any data impact. Revalidate identity, kernel,
storage/network, services and business behavior afterward. A healthy SSH login
is not complete workload recovery.

## Evidence handling and resumption

Preserve the original pre/post snapshots and failed report. A recovered machine
may have a changed boot ID but the wrong planned kernel/package; the verifier
should continue to hold that maintenance change. Document recovery separately
rather than changing expected values retroactively to turn the result green.

Resuming a wave needs a fresh diagnosis, revised reviewed plan if needed,
valid evidence, reapproved window and owner sign-off. A timeout or missing
health signal is unknown, not success. No action in this runbook is executed
automatically by the Python code.
