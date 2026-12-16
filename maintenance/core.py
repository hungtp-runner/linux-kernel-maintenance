from datetime import datetime, timezone, timedelta
import re
import uuid

APPROVALS = {"change_approved", "window_confirmed", "console_verified", "backup_verified",
             "restore_rehearsed", "advisory_reviewed", "package_plan_reviewed",
             "platform_compatibility_reviewed", "boot_space_reviewed"}


def fields(data, expected):
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError("invalid schema fields")


def label(value, pattern, maximum=128):
    if not isinstance(value, str) or len(value) > maximum or not re.fullmatch(pattern, value):
        raise ValueError("invalid label")
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("UTC second-precision timestamp required")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def hostname(value):
    label(value, r"[a-z0-9.-]+", 253)
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in value.split(".")):
        raise ValueError("invalid target")
    return value


def plan(data):
    fields(data, {"change_id", "target", "expected_kernel", "package", "approvals"})
    label(data["change_id"], r"[A-Z][A-Z0-9-]{1,63}")
    hostname(data["target"])
    label(data["expected_kernel"], r"[A-Za-z0-9][A-Za-z0-9._+-]*")
    fields(data["package"], {"name", "version"})
    label(data["package"]["name"], r"[a-z0-9][a-z0-9+.-]*")
    label(data["package"]["version"], r"[A-Za-z0-9][A-Za-z0-9.+:~_-]*")
    fields(data["approvals"], APPROVALS)
    if any(type(value) is not bool and value is not None for value in data["approvals"].values()):
        raise ValueError("approval must be boolean or null")
    return data


def snapshot(data):
    fields(data, {"target", "captured_at", "platform", "boot_id", "running_kernel",
                  "package", "dpkg_audit", "failed_services", "application_health", "reboot_marker"})
    hostname(data["target"])
    timestamp(data["captured_at"])
    if data["platform"] not in ("vm", "baremetal", "container", "unknown"):
        raise ValueError("invalid platform")
    if not isinstance(data["boot_id"], str):
        raise ValueError("invalid boot ID")
    identity = uuid.UUID(data["boot_id"])
    if identity.int == 0 or str(identity) != data["boot_id"]:
        raise ValueError("canonical nonzero boot UUID required")
    label(data["running_kernel"], r"[A-Za-z0-9][A-Za-z0-9._+-]*")
    fields(data["package"], {"name", "version", "state"})
    label(data["package"]["name"], r"[a-z0-9][a-z0-9+.-]*")
    if data["package"]["state"] not in ("installed", "absent", "broken", "unknown"):
        raise ValueError("invalid package state")
    if data["package"]["state"] == "installed":
        label(data["package"]["version"], r"[A-Za-z0-9][A-Za-z0-9.+:~_-]*")
    elif data["package"]["version"] is not None:
        raise ValueError("non-installed package version must be null")
    if data["dpkg_audit"] not in ("clean", "issues", "unknown"):
        raise ValueError("invalid dpkg status")
    services = data["failed_services"]
    if services is not None:
        if not isinstance(services, list) or len(services) > 100:
            raise ValueError("invalid service evidence")
        for service in services:
            label(service, r"[A-Za-z0-9][A-Za-z0-9@_.:-]*")
        if len(set(services)) != len(services):
            raise ValueError("duplicate services")
    if data["application_health"] not in ("pass", "fail", "unknown"):
        raise ValueError("invalid application health")
    if type(data["reboot_marker"]) is not bool and data["reboot_marker"] is not None:
        raise ValueError("invalid reboot evidence")
    return data


def common(plan_data, evidence, now):
    reasons = []
    if evidence["target"] != plan_data["target"]:
        reasons.append("target_mismatch")
    if evidence["platform"] not in ("vm", "baremetal"):
        reasons.append("unsupported_or_unknown_platform")
    age = now - timestamp(evidence["captured_at"])
    if age > timedelta(hours=24):
        reasons.append("stale_evidence")
    if age < -timedelta(minutes=5):
        reasons.append("future_evidence")
    if evidence["dpkg_audit"] != "clean":
        reasons.append("package_database_not_confirmed_clean")
    if evidence["failed_services"] != []:
        reasons.append("services_failed_or_unknown")
    if evidence["application_health"] != "pass":
        reasons.append("application_not_confirmed_healthy")
    if evidence["package"]["name"] != plan_data["package"]["name"]:
        reasons.append("package_name_mismatch")
    if evidence["package"]["state"] in ("broken", "unknown"):
        reasons.append("package_state_broken_or_unknown")
    return reasons


def report(plan_data, phase, reasons, observations):
    return {"schema_version": 1, "change_id": plan_data["change_id"], "target": plan_data["target"],
            "phase": phase, "status": "hold" if reasons else "evidence_checks_passed",
            "changes_applied": False, "blocking_reasons": sorted(set(reasons)),
            "observations": observations,
            "limitations": ["Operator-supplied evidence and approvals are not independently attested",
                            "Passing checks is not authorization, a CVE verdict or fleet promotion",
                            "No patch, reboot, module operation or remote command is executed"]}


def readiness(plan_data, before, now=None):
    plan_data, before = plan(plan_data), snapshot(before)
    now = datetime.now(timezone.utc) if now is None else now
    reasons = common(plan_data, before, now)
    reasons.extend("missing_approval:" + key for key, value in plan_data["approvals"].items() if value is not True)
    if before["reboot_marker"] is None:
        reasons.append("reboot_marker_unknown")
    return report(plan_data, "preflight", reasons,
                  ["Pending reboot marker is context, not a vulnerability verdict",
                   "Readiness requires operator review and an approved canary before execution"])


def verify(plan_data, before, after, now=None):
    plan_data, before, after = plan(plan_data), snapshot(before), snapshot(after)
    now = datetime.now(timezone.utc) if now is None else now
    baseline = readiness(plan_data, before, now)
    reasons = ["preflight:" + item for item in baseline["blocking_reasons"]]
    reasons.extend(common(plan_data, after, now))
    if timestamp(after["captured_at"]) <= timestamp(before["captured_at"]):
        reasons.append("post_evidence_not_after_baseline")
    if before["platform"] != after["platform"]:
        reasons.append("platform_changed")
    if before["boot_id"] == after["boot_id"]:
        reasons.append("reboot_not_observed")
    if after["running_kernel"] != plan_data["expected_kernel"]:
        reasons.append("unexpected_running_kernel")
    if after["package"]["state"] != "installed" or after["package"]["version"] != plan_data["package"]["version"]:
        reasons.append("expected_package_not_confirmed_installed")
    if after["reboot_marker"] is not False:
        reasons.append("reboot_marker_present_or_unknown")
    return report(plan_data, "verify", reasons,
                  ["Boot ID change plus exact intended kernel/package are checked, not package version ordering",
                   "This runbook models reboot-based maintenance; livepatch-only changes are out of scope",
                   "Application, restore and advisory claims still require independent operator evidence"])
