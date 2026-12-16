# Verification evidence

## Local results — 2026-12-16

- Python 3.12.3 on the controller: **24 tests passed**.
- Ubuntu 26.04 / Python 3.14.4 container: **24 tests passed**.
- Docker used non-root UID 65532, read-only root, bounded temporary /tmp,
  no capabilities, no-new-privileges, no host mounts/ports and no external network.
- Tests explicitly cover real CLI exit codes 0/1/2 and absence of an apply mode.
  Pure engine checks run with subprocess/network access patched to fail.

Coverage includes every false/unknown approval, schema/type errors, stale/future
timestamps, mismatched target/platform, failed/unknown health, absent target
package before install, exact intended post package/kernel, boot-ID change,
chronology and preserving failed preflight conditions during verification.

Tests build synthetic passing fixtures with approved flags; this is not a claim
that any real change was approved. CLI tests use current synthetic timestamps;
unit tests use a fixed injected clock. Committed examples intentionally hold
because their approval flags are false and their timestamps eventually expire.

The image base digest is pinned, but apt packages are not immutable snapshots.
The container is removed automatically; the local image/cache remains. CI config
does not by itself establish a passed remote run.

## Not established by these tests

No VM was patched or rebooted. No backup, console, restore, package dependency
plan, vendor fixed-version mapping, running-kernel integrity, workload health or
fleet rollout was independently verified. A container shares the host kernel
and cannot prove a kernel update/reboot procedure. No live CVE remediation or
company system change is claimed.
