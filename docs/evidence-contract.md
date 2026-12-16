# Evidence contract

Inputs have exact field sets; extra keys, including accidental credentials, are
rejected rather than copied into reports. Unknown/uncollected values must stay
unknown, not be converted to success. Files must be UTF-8 JSON, at most 64 KiB.

## Plan

Use examples/plan.json as the schema reference. `change_id` and `target` link
to an independently retained approved change record. `expected_kernel` is the
exact intended running release string, not a vulnerability threshold.
`package.name/version` identify the specific binary kernel package/version
selected by the operator, not an unreviewed “latest” or a metapackage alone.

Approvals accept only true/false/null. All nine must be true to pass preflight:
change, window, console, backup, restore rehearsal, advisory, package plan,
platform compatibility and boot-space reviews. They are attestations from the
operator, not an approval workflow implemented by this program.

## Before and after snapshots

| Field | Meaning and handling |
| --- | --- |
| `target` | Same intended host label as the plan; not independently attested identity |
| `captured_at` | UTC `YYYY-MM-DDTHH:MM:SSZ`; actual capture time, never edited to bypass freshness |
| `platform` | `vm`, `baremetal`, `container` or `unknown`; last two hold |
| `boot_id` | Canonical nonzero UUID captured from the intended host |
| `running_kernel` | Exact observed release, not an inferred installed kernel |
| `package` | Plan's target package name, state and exact installed version |
| `dpkg_audit` | `clean`, `issues` or `unknown`; collection failures are unknown |
| `failed_services` | Empty list when successfully checked clean; names when failed; null when unknown |
| `application_health` | `pass`, `fail` or `unknown`, from workload-specific checks |
| `reboot_marker` | True when observed present, false when confirmed absent, null when not checked |

Package states are `installed`, `absent`, `broken`, `unknown`. Version is text
only when installed, otherwise null. The target package may be absent before
maintenance, but must be installed at the exact planned version afterward.
Package database health is evaluated separately; do not label a half-configured
package as installed just because a version string is available.

## Time and post-change checks

Evidence older than 24 hours holds; more than five minutes ahead of evaluation
time holds. This is a fixed lab policy, not a universal maintenance standard.
Post evidence must be strictly later than baseline and on the same declared
platform/target. Verification rechecks preflight evidence at current time, so
a baseline older than 24 hours also blocks verification. Long maintenance
windows require a separately reviewed policy change, not falsified timestamps.

The boot ID must change. A changed `uname -r` alone is not enough; conversely,
the expected release string need not differ if the reviewed change requires a
reboot without changing that string. The exact intended package/version and
healthy post-state are still required. Boot ID changes are operator evidence,
not independent proof of host continuity or that every service was restored.

Before/after snapshots do not contain automated collection code. Retain trusted
command output, timestamps, source host identity and review links separately.
The example values are fictional fixtures and should never be installed.
