"""Run the shipped asset only inside disposable Git repositories."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ASSET = Path(__file__).resolve().parents[1] / 'references/guides/elixir/assets/coverage-ratchet.sh'


class CoverageTest(unittest.TestCase):
    def test_pipeline_failures_and_success(self):
        for test_exit, reporter_exit, total, expected, floor in [
            (7, 0, 90, False, '70'), (0, 8, 90, False, '70'),
            (0, 0, 70, True, '70'), (0, 0, 90, True, '70'),
            (0, 0, 60, False, '70'),
        ]:
            with self.subTest(test_exit=test_exit, reporter_exit=reporter_exit, total=total), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                scripts = root / 'scripts/quality'
                scripts.mkdir(parents=True)
                shutil.copy2(ASSET, scripts / 'coverage-ratchet.sh')
                (root / '.coverage-floor').write_text('70\n')
                mix = root / 'mix'
                mix.write_text(f'#!/bin/sh\nif [ "$1" = test ]; then\n echo "| {total}% | Total |"\n exit {test_exit}\nfi\necho "| {total}% | Total |"\nexit {reporter_exit}\n')
                mix.chmod(0o755)
                for args in [('init', '-q'), ('config', 'user.name', 'Fixture'), ('config', 'user.email', 'fixture@example.invalid'), ('add', '.'), ('commit', '-qm', 'fixture')]:
                    subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)
                (root / 'unrelated').write_text('already staged')
                subprocess.run(['git', 'add', 'unrelated'], cwd=root, check=True)
                head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root)
                result = subprocess.run(['bash', str(scripts / 'coverage-ratchet.sh')], cwd=root, env={**os.environ, 'PATH': str(root) + os.pathsep + os.environ['PATH']}, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, expected, result.stdout + result.stderr)
                self.assertEqual((root / '.coverage-floor').read_text().strip(), floor)
                self.assertEqual(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root), head)
                if expected and total > 70:
                    self.assertIn('Review raising .coverage-floor to 90%', result.stdout)
                staged = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=root, text=True)
                self.assertEqual(staged.splitlines(), ['unrelated'])
