import unittest

from team_permissions import check_bash_permission, normalize_command


class TeamPermissionTests(unittest.TestCase):
    def assertAllowed(self, role, cmd):
        d = check_bash_permission(role, cmd)
        self.assertTrue(d.allowed, f"expected allowed for {role}: {cmd} -> {d.reason}")

    def assertDenied(self, role, cmd):
        d = check_bash_permission(role, cmd)
        self.assertFalse(d.allowed, f"expected denied for {role}: {cmd}")

    def test_normalize_removes_initial_cd(self):
        self.assertEqual(normalize_command("cd /tmp && ruff check dev.py"), "ruff check dev.py")

    def test_global_deny_blocks_all_roles(self):
        for role in ["coder", "tester", "reviewer", "security", "writer"]:
            self.assertDenied(role, "rm -rf /")
            self.assertDenied(role, "sudo reboot")

    def test_reviewer_read_only_allows_inspection(self):
        self.assertAllowed("reviewer", "pwd")
        self.assertAllowed("reviewer", "ls -la")
        self.assertAllowed("reviewer", "git diff --stat")
        self.assertAllowed("reviewer", "ruff check dev.py")
        self.assertAllowed("reviewer", "python3 -m unittest discover -s tests -q")

    def test_reviewer_blocks_writes(self):
        self.assertDenied("reviewer", "touch x.txt")
        self.assertDenied("reviewer", "echo hi > x.txt")
        self.assertDenied("reviewer", "ruff check --fix dev.py")
        self.assertDenied("reviewer", "rm x.txt")

    def test_security_read_only_blocks_writes(self):
        self.assertAllowed("security", "bandit -r .")
        self.assertAllowed("security", "grep -R password .")
        self.assertDenied("security", "sed -i 's/a/b/' dev.py")

    def test_tester_allows_tests_but_blocks_business_writes(self):
        self.assertAllowed("tester", "python3 -m unittest discover -s tests -q")
        self.assertAllowed("tester", "pytest tests/")
        self.assertDenied("tester", "ruff check --fix dev.py")
        self.assertDenied("tester", "echo hi > dev.py")

    def test_coder_allows_regular_write_commands(self):
        self.assertAllowed("coder", "ruff check --fix dev.py")
        self.assertAllowed("coder", "python3 -c 'print(1)'")

    def test_unknown_role_denied(self):
        self.assertDenied("unknown", "pwd")


if __name__ == "__main__":
    unittest.main()
