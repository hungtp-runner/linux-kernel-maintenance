from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from maintenance.core import APPROVALS, plan, snapshot, readiness, verify

NOW = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)


def fixtures():
    change = {"change_id": "CHANGE-LAB-001", "target": "canary.lab.example.com", "expected_kernel": "lab-kernel-b",
              "package": {"name": "linux-image-lab", "version": "2.0-lab1"},
              "approvals": {key: True for key in APPROVALS}}
    before = {"target": change["target"], "captured_at": "2026-12-16T08:00:00Z", "platform": "vm",
              "boot_id": "11111111-1111-4111-8111-111111111111", "running_kernel": "lab-kernel-a",
              "package": {"name": "linux-image-lab", "version": "1.0-lab1", "state": "installed"},
              "dpkg_audit": "clean", "failed_services": [], "application_health": "pass", "reboot_marker": True}
    after = deepcopy(before)
    after.update(captured_at="2026-12-16T09:00:00Z", boot_id="22222222-2222-4222-8222-222222222222",
                 running_kernel="lab-kernel-b", reboot_marker=False,
                 package={"name": "linux-image-lab", "version": "2.0-lab1", "state": "installed"})
    return change, before, after


class SchemaTests(unittest.TestCase):
    def test_valid(self):
        change, before, _ = fixtures()
        self.assertEqual(plan(change), change)
        self.assertEqual(snapshot(before), before)

    def test_extra_fields_and_credentials_are_refused(self):
        change, before, _ = fixtures()
        for value in (change | {"token": "not-a-real-token"}, [], {}):
            with self.assertRaises(ValueError):
                plan(value)
        with self.assertRaises(ValueError):
            snapshot(before | {"password": "synthetic"})

    def test_approval_truthiness_not_accepted(self):
        for value in ("true", 1, [], {}):
            change, _, _ = fixtures()
            change["approvals"]["change_approved"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                plan(change)

    def test_kernel_and_package_labels_refuse_commands(self):
        for value in ("-option", "kernel;reboot", "kernel\nother", "", "x" * 129):
            change, _, _ = fixtures()
            change["expected_kernel"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                plan(change)

    def test_boot_uuid_must_be_canonical_and_nonzero(self):
        _, before, _ = fixtures()
        for identity in ("", 1, "0" * 32, "00000000-0000-0000-0000-000000000000", "1" * 32):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                snapshot(before | {"boot_id": identity})

    def test_service_evidence_validation(self):
        _, before, _ = fixtures()
        for services in ("none", ["app.service", "app.service"], ["app;reboot"], [1]):
            with self.subTest(services=services), self.assertRaises(ValueError):
                snapshot(before | {"failed_services": services})

    def test_timestamp_must_be_explicit_utc(self):
        _, before, _ = fixtures()
        for value in ("2026-12-16", "2026-12-16T08:00:00", "2026-12-16T08:00:00+00:00", "2026-13-16T08:00:00Z"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                snapshot(before | {"captured_at": value})

    def test_noninstalled_package_has_no_invented_version(self):
        _, before, _ = fixtures()
        before["package"]["state"] = "absent"
        with self.assertRaises(ValueError):
            snapshot(before)
        before["package"]["version"] = None
        snapshot(before)


class PreflightTests(unittest.TestCase):
    def test_ready_is_not_apply_or_security_verdict(self):
        change, before, _ = fixtures()
        result = readiness(change, before, NOW)
        self.assertEqual(result["status"], "evidence_checks_passed")
        self.assertFalse(result["changes_applied"])
        self.assertIn("not authorization", " ".join(result["limitations"]))

    def test_every_false_or_unknown_approval_blocks(self):
        for key in APPROVALS:
            for value in (False, None):
                change, before, _ = fixtures()
                change["approvals"][key] = value
                with self.subTest(key=key, value=value):
                    self.assertIn("missing_approval:" + key, readiness(change, before, NOW)["blocking_reasons"])

    def test_container_unknown_and_identity_mismatch_block(self):
        change, before, _ = fixtures()
        for changes, reason in (({"platform": "container"}, "unsupported_or_unknown_platform"),
                                ({"platform": "unknown"}, "unsupported_or_unknown_platform"),
                                ({"target": "other.lab.example.com"}, "target_mismatch")):
            self.assertIn(reason, readiness(change, before | changes, NOW)["blocking_reasons"])

    def test_unhealthy_or_unknown_baseline_blocks(self):
        change, before, _ = fixtures()
        for changes in ({"dpkg_audit": "issues"}, {"dpkg_audit": "unknown"},
                        {"failed_services": ["app.service"]}, {"failed_services": None},
                        {"application_health": "fail"}, {"application_health": "unknown"}, {"reboot_marker": None}):
            with self.subTest(changes=changes):
                self.assertEqual(readiness(change, before | changes, NOW)["status"], "hold")

    def test_stale_and_future_evidence_hold(self):
        change, before, _ = fixtures()
        for stamp, reason in (("2026-12-15T09:59:59Z", "stale_evidence"),
                              ("2026-12-16T10:05:01Z", "future_evidence")):
            self.assertIn(reason, readiness(change, before | {"captured_at": stamp}, NOW)["blocking_reasons"])
        for stamp in ("2026-12-15T10:00:00Z", "2026-12-16T10:05:00Z"):
            self.assertEqual(readiness(change, before | {"captured_at": stamp}, NOW)["status"], "evidence_checks_passed")

    def test_target_package_may_be_absent_before_installation(self):
        change, before, _ = fixtures()
        before["package"].update(state="absent", version=None)
        self.assertEqual(readiness(change, before, NOW)["status"], "evidence_checks_passed")


class VerificationTests(unittest.TestCase):
    def test_post_evidence_checks_pass(self):
        change, before, after = fixtures()
        result = verify(change, before, after, NOW)
        self.assertEqual(result["status"], "evidence_checks_passed")
        self.assertFalse(result["changes_applied"])

    def test_changed_boot_id_is_required_even_if_versions_match(self):
        change, before, after = fixtures()
        after["boot_id"] = before["boot_id"]
        self.assertIn("reboot_not_observed", verify(change, before, after, NOW)["blocking_reasons"])

    def test_exact_kernel_and_package_version_required(self):
        change, before, after = fixtures()
        bad_kernel = after | {"running_kernel": "newer-looking-but-unapproved-kernel"}
        self.assertIn("unexpected_running_kernel", verify(change, before, bad_kernel, NOW)["blocking_reasons"])
        after["package"]["version"] = "99.0-lab1"
        self.assertIn("expected_package_not_confirmed_installed", verify(change, before, after, NOW)["blocking_reasons"])

    def test_kernel_string_change_is_not_required_if_boot_really_changed(self):
        change, before, after = fixtures()
        before["running_kernel"] = change["expected_kernel"]
        self.assertEqual(verify(change, before, after, NOW)["status"], "evidence_checks_passed")

    def test_health_reboot_and_target_regressions_hold(self):
        change, before, after = fixtures()
        for changes in ({"reboot_marker": True}, {"reboot_marker": None}, {"failed_services": None},
                        {"failed_services": ["app.service"]}, {"application_health": "fail"},
                        {"dpkg_audit": "issues"}, {"target": "other.lab.example.com"}, {"platform": "baremetal"}):
            with self.subTest(changes=changes):
                self.assertEqual(verify(change, before, after | changes, NOW)["status"], "hold")

    def test_post_must_follow_before(self):
        change, before, after = fixtures()
        for stamp in (before["captured_at"], "2026-12-16T07:00:00Z"):
            result = verify(change, before, after | {"captured_at": stamp}, NOW)
            self.assertIn("post_evidence_not_after_baseline", result["blocking_reasons"])

    def test_bad_preflight_cannot_be_erased_by_good_post_snapshot(self):
        change, before, after = fixtures()
        change["approvals"]["restore_rehearsed"] = None
        self.assertIn("preflight:missing_approval:restore_rehearsed", verify(change, before, after, NOW)["blocking_reasons"])

    def test_engine_does_not_start_commands_or_network(self):
        change, before, after = fixtures()
        with patch("subprocess.run", side_effect=AssertionError("no command")), patch("socket.socket", side_effect=AssertionError("no network")):
            self.assertEqual(readiness(change, before, NOW)["status"], "evidence_checks_passed")
            self.assertEqual(verify(change, before, after, NOW)["status"], "evidence_checks_passed")


class CLITests(unittest.TestCase):
    def test_real_cli_exit_codes_and_sanitized_failure(self):
        change, before, after = fixtures()
        current = datetime.now(timezone.utc).replace(microsecond=0)
        before["captured_at"] = (current - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        after["captured_at"] = (current - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            change_path, before_path, after_path = [root / name for name in ("plan.json", "before.json", "after.json")]
            for path, value in ((change_path, change), (before_path, before), (after_path, after)):
                path.write_text(json.dumps(value))
            argv = [sys.executable, "-m", "maintenance", "verify", "--plan", str(change_path),
                    "--before", str(before_path), "--after", str(after_path)]
            result = subprocess.run(argv, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            change["approvals"]["change_approved"] = False
            change_path.write_text(json.dumps(change))
            self.assertEqual(subprocess.run(argv, capture_output=True, timeout=5).returncode, 1)
            change_path.write_text('{"private_key":"synthetic-private-content"}')
            result = subprocess.run(argv, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"synthetic-private-content", result.stderr)

    def test_apply_mode_does_not_exist(self):
        result = subprocess.run([sys.executable, "-m", "maintenance", "apply"], capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
