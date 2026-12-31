"""Black-box release checks. Run with /usr/bin/python3 -I tests/test_launch.py."""
import hashlib
import os
import pty
import select
import subprocess as sp
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / 'launch'
ENV = {'PATH': '/usr/bin:/bin', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}


class LaunchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.root = self.repo / '.git/launch'
        self.current = self.root / 'current'
        self.site = self.repo / 'site'
        self.site.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'Demo')
        self.git('config', 'user.email', 'demo@example.org')
        self.git('commit', '--allow-empty', '-qm', 'base')
        self.merge('first')
        self.launch('init', '-y', '.')

    def git(self, *args):
        return sp.check_output(['git', *args], cwd=self.repo, env=ENV, timeout=15).decode().strip()

    def launch(self, *args, error=None):
        result = sp.run([TOOL, *args], cwd=self.repo, env=ENV, timeout=15,
                        stdin=sp.DEVNULL, capture_output=True, text=True)
        if error:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(error, result.stderr)
            self.assertNotIn('Traceback', result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def merge(self, name):
        self.git('switch', '-qc', name)
        (self.site / 'index.html').write_text(name)
        self.git('add', 'site')
        self.git('commit', '-qm', name)
        (self.repo / 'SHA256SUMS').write_text(self.launch('manifest'))
        self.git('add', 'SHA256SUMS')
        self.git('commit', '-qm', 'checksums')
        self.head = self.git('rev-parse', 'HEAD')
        self.git('switch', '-q', 'main')
        self.git('merge', '--no-ff', '-qm', 'merge', name)

    def publish(self):
        self.launch('-c', '--expect', self.head)
        self.launch('-y')

    def test_pin_is_never_silently_dropped(self):
        for bad in ('', ' ', self.head[:8], 'z' * 40):
            self.launch('-c', '--expect', bad, error='40-character')
        self.assertFalse((self.root / 'review').exists())
        self.publish()

    def test_changed_merge_tree(self):
        (self.site / 'index.html').write_text('unreviewed')
        self.git('add', 'site')
        self.git('commit', '--amend', '--no-edit', '-q')
        self.launch('-n', '--expect', self.head, error='differs from the reviewed')
        self.assertFalse(self.current.exists())

    def test_plans_are_single_use_even_on_failure(self):
        self.launch('-c')
        self.launch('-c', '--expect', '0' * 40, error='Unexpected PR head')
        self.launch('-y', error='No saved plan')
        self.launch('-c')
        self.launch('-y', '--expect', '0' * 40, error='Unexpected PR head')
        self.launch('-y', error='No saved plan')
        self.assertFalse(self.current.exists())

    def test_extra_subtree_and_file_mode(self):
        self.publish()
        extra = self.current / 'extra'
        extra.mkdir()
        self.launch('-v', error='Unexpected directory')
        (extra / 'file').touch()
        extra.chmod(0)
        try:
            self.launch('-v', error='Unexpected directory')
        finally:
            extra.chmod(0o700)
        (extra / 'file').unlink()
        extra.rmdir()
        (self.current / 'index.html').chmod(0o700)
        self.launch('-v', error='Unexpected file type or mode')

    def test_verification_rejects_links(self):
        self.publish()
        page = self.current / 'index.html'
        other = self.repo / 'identical'
        page.rename(other)
        page.symlink_to(other)
        self.launch('-v', error='Unexpected file type or mode')
        page.unlink()
        os.link(other, page)
        self.launch('-v', error='Unexpected file type or mode')

    def test_binary_data_and_duplicate_objects(self):
        data = b'\x00\n\xff' * 30000
        files = {'a.bin': data, 'b.bin': data, 'empty': b'', 'index.html': b'second'}
        for name, body in files.items():
            (self.site / name).write_bytes(body)
        self.merge('second')
        expected = ''.join(f'{hashlib.sha256(body).hexdigest()}  site/{name}\n'
                           for name, body in sorted(files.items()))
        self.assertEqual(self.launch('manifest'), expected)
        self.launch('add', '--yes', '.')
        self.publish()
        self.assertEqual({p.name: p.read_bytes() for p in self.current.iterdir()}, files)

    def test_expanded_policy_requires_review(self):
        self.publish()
        (self.site / 'added').touch()
        self.merge('second')
        self.launch('add', '-y', 'added')
        self.assertIn('differs from the live selection', self.launch('-v'))
        self.assertFalse((self.current / 'added').exists())

    def test_file_limit(self):
        for i in range(500):
            (self.site / str(i)).touch()
        self.git('add', 'site')
        self.git('commit', '-qm', '501 files')
        self.launch('manifest', error='Too many source files')

    def test_large_blob(self):
        with (self.site / 'large').open('wb') as file:
            file.truncate(8 * 1024 * 1024 + 1)
        self.git('add', 'site')
        self.git('commit', '-qm', 'oversize')
        self.launch('manifest', error='Size limit')

    def confirm(self, change, answer=b'y'):
        """Keep a real terminal open while changing a reviewed input."""
        master, slave = pty.openpty()
        try:
            with sp.Popen([TOOL], cwd=self.repo, env=ENV, stdin=slave, stdout=sp.PIPE,
                          stderr=sp.PIPE) as process:
                try:
                    output = b''
                    while b'Switch current?' not in output:
                        self.assertTrue(select.select([process.stdout], [], [], 5)[0], output)
                        output += os.read(process.stdout.fileno(), 4096)
                    change()
                    os.write(master, answer + b'\n')
                    _, error = process.communicate(timeout=5)
                    return process.returncode, error.decode()
                finally:
                    if process.poll() is None:
                        process.kill()
        finally:
            os.close(master)
            os.close(slave)

    def test_cancel_and_lock(self):
        status, error = self.confirm(
            lambda: self.launch('-c', error='holds the lock'), answer=b'')
        self.assertEqual(status, 0, error)
        self.assertFalse(self.current.exists())
        self.assertEqual(self.confirm(lambda: None), (0, ''))
        self.launch('-v')

    def test_moving_main_while_prompted(self):
        status, error = self.confirm(lambda: self.merge('second'))
        self.assertNotEqual(status, 0)
        self.assertIn('Main moved', error)
        self.assertFalse(self.current.exists())
        self.assertEqual(list(self.root.glob('release-*')), [])

    def test_changed_live_file_while_prompted(self):
        self.publish()
        previous = os.readlink(self.current)
        self.merge('second')
        status, error = self.confirm(lambda: (self.current / 'index.html').write_text('edited'))
        self.assertNotEqual(status, 0)
        self.assertIn('Release differs from Git', error)
        self.assertEqual(os.readlink(self.current), previous)
        self.assertEqual(len(list(self.root.glob('release-*'))), 1)


if __name__ == '__main__':
    unittest.main()
