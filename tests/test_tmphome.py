import os
import signal
import subprocess
import tempfile
import time
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'tmphome')


class Tmphome(unittest.TestCase):
	def run_it(self, *args, **kw):
		return subprocess.run([BIN, *args], check=False, capture_output=True, text=True, timeout=30, **kw)

	def test_every_folder_is_new_and_goes_again(self):
		names = [
			'HOME',
			'XDG_CONFIG_HOME',
			'XDG_CACHE_HOME',
			'XDG_DATA_HOME',
			'XDG_STATE_HOME',
			'XDG_RUNTIME_DIR',
			'GNUPGHOME',
			'TMPDIR',
		]
		env = {
			**os.environ,
			'SSH_AUTH_SOCK': '/x',
			'TMUX': '/x',
			'DBUS_SESSION_BUS_ADDRESS': 'x',
			'GIT_CONFIG_GLOBAL': '/x',
		}
		show = '; '.join(f'test -w "${n}" && echo "${n}"' for n in names)
		r = self.run_it(show + '; echo "[$SSH_AUTH_SOCK$TMUX$DBUS_SESSION_BUS_ADDRESS$GIT_CONFIG_GLOBAL]"', env=env)
		*folders, rest = r.stdout.splitlines()
		self.assertEqual((len(folders), rest), (len(names), '[]'), r.stderr)
		for f in folders:
			self.assertTrue(f.startswith('/tmp/tmphome.'), f)
			self.assertFalse(os.path.exists(f), f)

	def test_stdin_arguments_and_exit_code_pass_through(self):
		r = self.run_it('--', 'sh', '-c', 'cat; echo "$1"; exit 7', 'sh', 'a  b', input='in\n')
		self.assertEqual((r.returncode, r.stdout), (7, 'in\na  b\n'))

	def test_usage(self):
		self.assertEqual(self.run_it().returncode, 2)
		self.assertEqual(self.run_it('--nope', 'true').returncode, 2)
		self.assertIn('tmphome [-k]', self.run_it('-h').stdout)

	def test_keep(self):
		r = self.run_it('-k', 'echo hi > ~/file')
		kept = r.stderr.split('kept ')[1].strip()
		with open(f'{kept}/home/file') as f:
			self.assertEqual(f.read(), 'hi\n')
		subprocess.run(['rm', '-r', kept], check=True)

	def test_a_signal_stops_the_command_and_removes_the_folder(self):
		with tempfile.TemporaryDirectory() as d:
			p = subprocess.Popen([BIN, f'echo $HOME $$ > {d}/up; exec sleep 60'])
			for _ in range(100):
				if os.path.exists(f'{d}/up') and os.path.getsize(f'{d}/up'):
					break
				time.sleep(0.05)
			with open(f'{d}/up') as f:
				home, pid = f.read().split()
			p.send_signal(signal.SIGTERM)
			self.assertEqual(p.wait(20), 143)
			self.assertFalse(os.path.exists(home))
			time.sleep(0.2)
			self.assertFalse(os.path.exists(f'/proc/{pid}'))


if __name__ == '__main__':
	unittest.main()
