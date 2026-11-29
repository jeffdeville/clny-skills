"""Exercise the shipped Mix task in a disposable project with a real Git history."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ASSET = Path(__file__).resolve().parents[1] / 'references/guides/elixir/assets/boundary_surface.ex'


@unittest.skipUnless(shutil.which('mix'), 'optional Elixir asset requires Mix')
class BoundarySurfaceTest(unittest.TestCase):
    def test_only_committing_the_updated_baseline_accepts_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def run(*args, succeeds=True, cwd=root):
                result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, succeeds, result.stdout + result.stderr)
                return result.stdout + result.stderr

            if not os.environ.get('CLNY_ELIXIR_DEPS'):
                codec = subprocess.run(['elixir', '-e', 'System.halt(if Code.ensure_loaded?(JSON), do: 0, else: 1)'],
                                       cwd=root, capture_output=True)
                if codec.returncode == 1:
                    self.skipTest('offline JSON fixture needs Elixir 1.18+ or CLNY_ELIXIR_DEPS')
                self.assertEqual(codec.returncode, 0, codec.stderr)
            (root / 'lib').mkdir()
            (root / 'mix.exs').write_text("""
defmodule Probe.Project do
  use Mix.Project
  def project, do: [app: :probe, version: "0.1.0", deps: deps()]
  defp deps do
    case System.get_env("CLNY_ELIXIR_DEPS") do
      nil -> []
      dir -> [{:boundary, path: Path.join(dir, "boundary")}, {:jason, path: Path.join(dir, "jason")}]
    end
  end
end
""")
            if not os.environ.get('CLNY_ELIXIR_DEPS'):
                # The task discovers declarations in the source. Only its JSON codec
                # and the compile-time Boundary marker need offline substitutes.
                (root / 'lib/fixture_support.ex').write_text("""
defmodule Boundary do
  defmacro __using__(_opts), do: nil
end
defmodule Jason do
  def encode!(data, _opts), do: JSON.encode!(data)
  def decode(data), do: JSON.decode(data)
  def decode!(data), do: JSON.decode!(data)
end
""")
            shutil.copy2(ASSET, root / 'lib/boundary_surface.ex')
            api = root / 'lib/api.ex'
            api.write_text('defmodule MyApp do\n use Boundary, exports: [Api]\nend\n'
                           'defmodule MyApp.Api do\n def first, do: :ok\nend\n')
            run('git', 'init', '-q')
            run('git', 'config', 'user.email', 'fixture@example.invalid')
            run('git', 'config', 'user.name', 'Fixture')
            run('mix', 'boundary_surface', '--update')
            self.assertIn('EXPANDED', run('mix', 'boundary_surface', '--check', succeeds=False))
            run('git', 'add', 'lib', 'mix.exs', 'boundary_surface.json')
            run('git', 'commit', '-qm', 'initial baseline')
            run('git', 'update-ref', 'refs/remotes/origin/main', 'HEAD')
            run('mix', 'boundary_surface', '--check')
            api.write_text(api.read_text().replace('def first', 'def second, do: :ok\n def first'))
            self.assertIn('EXPANDED', run('mix', 'boundary_surface', '--check', succeeds=False))
            run('mix', 'boundary_surface', '--update')
            run('git', 'add', 'lib/api.ex', 'boundary_surface.json')
            self.assertIn('EXPANDED', run('mix', 'boundary_surface', '--check', succeeds=False))
            run('git', 'commit', '-qm', 'accept expansion and refreshed baseline')
            self.assertIn('passed', run('mix', 'boundary_surface', '--check'))
            api.write_text(api.read_text().replace('def second', 'def third, do: :ok\n def second'))
            self.assertIn('EXPANDED', run('mix', 'boundary_surface', '--check', succeeds=False))

            # A depth-one clone has both snapshots but cannot establish their fork point.
            run('git', 'branch', 'baseline-origin', 'refs/remotes/origin/main')
            shallow = root / 'shallow'
            run('git', 'clone', '--quiet', '--no-local', '--depth=1', '.', str(shallow))
            run('git', 'fetch', '--depth=1', 'origin', '+baseline-origin:refs/remotes/origin/main', cwd=shallow)
            result = run('mix', 'boundary_surface', '--check', cwd=shallow, succeeds=False)
            self.assertIn('Fetch the shared history', result)
            run('git', 'fetch', '--unshallow', 'origin', 'HEAD', cwd=shallow)
            self.assertIn('passed', run('mix', 'boundary_surface', '--check', cwd=shallow))
