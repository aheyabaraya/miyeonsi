import subprocess
import sys
import unittest


class CliTests(unittest.TestCase):
    def test_deterministic_bytes(self):
        for command in ('count', 'budget'):
            with self.subTest(command=command):
                args = [sys.executable, '-m', 'db.tools.eventsys', command, '--json']
                self.assertEqual(subprocess.check_output(args), subprocess.check_output(args))
