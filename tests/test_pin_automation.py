import contextlib
import io
from pathlib import Path
import unittest
from unittest import mock

import pin_automation as pin


class FakeService:
    """Stands in for the OpenCode service and records each request."""

    def __init__(self, automations=()):
        self.automations = list(automations)
        self.calls = []

    def __call__(self, method, path, data=None):
        self.calls.append((method, path, data))
        if (method, path) == ("get", pin.AUTOMATIONS):
            return list(self.automations)
        if (method, path) == ("post", "/api/session"):
            return {"id": "ses_fixture"}
        if (method, path) == ("post", pin.AUTOMATIONS):
            created = {"id": "aut_fixture", "status": "active", **data}
            self.automations.append(created)
            return created
        if method == "delete" and path.startswith(pin.AUTOMATIONS + "/"):
            self.automations = [a for a in self.automations if a["id"] != path.rsplit("/", 1)[1]]
            return {}
        raise AssertionError(f"unexpected request: {method} {path}")


class PinAutomationTests(unittest.TestCase):
    def test_creates_a_session_then_a_shell_automation(self):
        service = FakeService()
        found, created = pin.ensure(Path("checkout"), "6 hours", service)
        self.assertTrue(created)
        self.assertEqual("aut_fixture", found["id"])
        session, automation = service.calls[1][2], service.calls[2][2]
        self.assertEqual({"directory": "checkout"}, session["location"])
        self.assertEqual([{"action": "shell", "resource": pin.COMMAND, "effect": "allow"}],
                         session["permissions"])
        self.assertEqual("ses_fixture", automation["sessionID"])
        self.assertEqual({"type": "every", "every": "6 hours"}, automation["trigger"])
        self.assertEqual({"type": "shell", "command": pin.COMMAND}, automation["action"])
        self.assertEqual("5 minutes", automation["timeout"])

    def test_an_existing_automation_is_not_duplicated(self):
        service = FakeService([{"id": "aut_old", "name": pin.NAME}, {"id": "aut_other", "name": "other"}])
        found, created = pin.ensure(Path("checkout"), "1 hour", service)
        self.assertFalse(created)
        self.assertEqual("aut_old", found["id"])
        self.assertEqual([("get", pin.AUTOMATIONS, None)], service.calls)

    def test_remove_deletes_only_the_named_automation(self):
        service = FakeService([{"id": "aut_old", "name": pin.NAME}, {"id": "aut_other", "name": "other"}])
        self.assertTrue(pin.remove(service))
        self.assertEqual(["aut_other"], [a["id"] for a in service.automations])
        self.assertFalse(pin.remove(service))

    def test_describe_reports_schedule_runs_and_last_line(self):
        text = pin.describe({"status": "active", "trigger": {"type": "every", "every": "6 hours"},
                             "runCount": 2, "lastOutput": "Exit code: 0\nAlready published OpenCode 2.6.4.\n"})
        self.assertEqual("active, every 6 hours, 2 runs; last result: Already published OpenCode 2.6.4.", text)

    def run_main(self, *argv, service=None):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(pin, "api", service or FakeService()), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pin.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_status_without_an_automation_fails_without_creating_one(self):
        service = FakeService()
        code, out, _ = self.run_main("--status", service=service)
        self.assertEqual(1, code)
        self.assertIn("No automation is set up", out)
        self.assertEqual([("get", pin.AUTOMATIONS, None)], service.calls)

    def test_service_errors_are_reported_and_fail(self):
        def broken(method, path, data=None):
            raise pin.AutomationError("A shell action needs a session")
        code, _, err = self.run_main("--status", service=broken)
        self.assertEqual(1, code)
        self.assertIn("A shell action needs a session", err)

    def test_the_clean_cache_checkout_is_refused(self):
        cache = (Path.home() / ".local/share/opencode-defaults").resolve()
        with mock.patch.object(pin, "__file__", str(cache / "pin_automation.py")):
            code, _, err = self.run_main()
        self.assertEqual(1, code)
        self.assertIn("authoring checkout", err)


if __name__ == "__main__":
    unittest.main()
