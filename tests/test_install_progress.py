import json
from pathlib import Path
import sys
import tempfile
import unittest

from kerbal.ckan import CKAN, operation_progress
from kerbal.files import ManagerError


class InstallProgressTests(unittest.TestCase):
    def test_byte_percentage_survives_package_changes_and_finishing_clears_it(self):
        progress = operation_progress('Downloading archive.zip ...\r12 MiB/sec - 500 MiB (30 sec) left - 42%')
        self.assertEqual((progress['phase'], progress['percent']), ('download', 42))
        progress = operation_progress('Installing Bluedog Design Bureau v1.14...\r200 MiB left - 84%', progress)
        self.assertEqual((progress['phase'], progress['percent']), ('install', 84))
        progress = operation_progress('Updating registry\nCommitting filesystem changes', progress)
        self.assertEqual(progress['phase'], 'commit')
        self.assertIsNone(progress['percent'])

    def test_unknown_output_never_invents_percentage(self):
        self.assertIsNone(operation_progress('Some upstream output 200%')['percent'])
        self.assertIsNone(operation_progress('1 B left - 101%')['percent'])

    def client(self, root, body):
        executable = root / 'ckan-fixture'
        executable.write_text('#!' + sys.executable + '\nimport sys\n'
                              'print("About to install:\\n * Fixture 1\\nContinue? [Y/n]",end="",flush=True)\n'
                              'assert sys.stdin.readline().strip()=="Y"\n' + body)
        executable.chmod(0o755)
        return CKAN(str(executable))

    def test_large_rewritten_progress_does_not_abort_and_keeps_latest_value(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            client = self.client(root, 'for i in range(100000):\n sys.stdout.write("\\r100 MiB left - 25%           ")\n'
                                      'print("\\r0 B left - 100%\\nFinished installing Fixture 1\\nDone!",flush=True)\n')
            approvals, reports = [], []
            result = client.execute(root, 'install', ['Fixture'], approve=approvals.append, report=reports.append)
            self.assertEqual(len(approvals), 1)
            self.assertIn('100%', result)
            self.assertIn('Done!', reports[-1])
            self.assertLess(len(result), 64001)

    def test_later_prompt_is_declined_even_after_progress_compaction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            client = self.client(root, 'print("\\r20 B left - 20%\\r10 B left - 50%\\nUnexpected? [Y/n]",end="",flush=True)\n'
                                      'answer=sys.stdin.readline().strip()\n'
                                      'open("answer", "w").write(answer)\n')
            with self.assertRaises(ManagerError):
                client.execute(root, 'install', ['Fixture'], approve=lambda _: None)
            self.assertEqual((root / 'answer').read_text(), 'N')
