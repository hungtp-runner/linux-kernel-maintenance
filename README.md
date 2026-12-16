# Linux Kernel Maintenance

An operations portfolio combining reviewed maintenance runbooks with a small,
dependency-free **offline evidence gate**. It models reboot-based Ubuntu kernel
maintenance: prerequisites, canary, post-change checks, rollout holds and recovery.

This repository does **not** install packages, reboot servers, load/unload kernel
modules, take snapshots or connect to infrastructure. It does not determine
whether a host is affected by or patched against a particular CVE.

## Workflow

```text
Vendor advisory + scoped change plan + baseline evidence
  -> offline preflight gate
  -> human approval -> manual canary maintenance (outside this tool)
  -> offline before/after verification -> human observation/sign-off
  -> next approved wave, or HOLD -> incident/recovery runbook
```

The gate evaluates operator-supplied JSON, not the server itself. A passing
result is not authorization to run a change or automatically promote a wave.

## Quick start

Python 3.10+; no pip packages, credentials or cloud resources required:

```bash
python3 -m unittest discover -s tests -v
python3 -m maintenance preflight --plan examples/plan.json --before examples/before.json
python3 -m maintenance verify --plan examples/plan.json \
  --before examples/before.json --after examples/after.json
```

The examples are synthetic, dated fixtures with every approval deliberately
**false**, so the gate returns `hold` and exit 1. They use fictional kernel and
package labels, not installable packages. Evidence also becomes stale after 24
hours. Do not change the system clock or treat edited fixture approvals as real
approval. Tests cover both positive and negative synthetic paths independently
of the current date.

| Exit | Meaning |
| --- | --- |
| 0 | Supplied evidence checks passed; operator review still required |
| 1 | Hold: one or more readiness/verification conditions are unmet |
| 2 | Invalid schema, unreadable input or malformed evidence |

There is no `apply` mode. Real evidence belongs in ignored, restricted `local/`,
not in this repository. See [input contract](docs/evidence-contract.md).

## What the gate checks

- Exact target, approved intended kernel/package and strict schema.
- Declared change/window, console, backup, restore rehearsal, advisory, package
  plan, platform compatibility and boot-space reviews.
- Freshness, supported VM/bare-metal scope, package database, services and
  application health. Unknown data is not converted into a clean result.
- Before/after chronology, changed boot ID, exact intended running kernel and
  installed package version, plus post-change reboot-marker status.
- Failed preflight evidence remains blocking during verification.

Package versions are compared for **exact equality with the reviewed plan**,
not sorted or judged against a hard-coded upstream kernel threshold. Selecting
the correct vendor-fixed package is an operator responsibility.

## Disposable container verification

```bash
docker --host unix:///var/run/docker.sock build --label portfolio.project=linux-kernel-maintenance \
  -t portfolio-kernel-maintenance:lab .
docker --host unix:///var/run/docker.sock run --rm --network none --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=32m --cap-drop ALL \
  --security-opt no-new-privileges --label portfolio.project=linux-kernel-maintenance \
  portfolio-kernel-maintenance:lab
```

Tests run as UID 65532 with no host mounts, ports or external network. Build
downloads public OS packages only if not cached; runtime executes synthetic
Python tests, never a kernel update. A container shares its host kernel, so this
is **not a reboot/kernel-maintenance lab**. The container is automatically
removed; the image/build cache remains local.

## Runbooks and evidence

- [Maintenance and canary](docs/maintenance-runbook.md)
- [Recovery and stop criteria](docs/recovery-runbook.md)
- [Evidence contract](docs/evidence-contract.md)
- [Design and source separation](docs/design.md)
- [Verification results](docs/verification.md)
- [Security boundaries](SECURITY.md)

This is a sanitized standalone redesign of maintenance/change-management work,
not a copy of corporate scripts, results, inventory or approval records.

## Author

Tran Phu Hung · [hungtp-runner](https://github.com/hungtp-runner)
