import os
import subprocess
import sys
import tempfile
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'on')


class On(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.d = tempfile.mkdtemp()
		# Fake remotes: the prefix runs the command locally with HOME pointing at a folder per host.
		cls.hosts = os.path.join(cls.d, 'hosts')
		with open(cls.hosts, 'w') as f:
			for name in ('alpha,a', 'beta'):
				home = os.path.join(cls.d, name.split(',')[0])
				os.makedirs(home)
				f.write(f'{name}  HOME={home} sh -c\n')
			f.write('down  sh -c "exit 255"\n')

	def on(self, *args, stdin=None):
		env = {**os.environ, 'ON_HOSTS': self.hosts}
		return subprocess.run(
			[sys.executable, BIN, *args], input=stdin, capture_output=True, text=True, env=env, check=False
		)

	def test_run_exit_code_and_stdin(self):
		r = self.on('a', 'echo $HOME; cat; exit 3', stdin='piped\n')
		self.assertEqual(r.returncode, 3)
		self.assertIn('alpha', r.stdout)
		self.assertIn('piped', r.stdout)

	def test_local_bin_is_on_path(self):
		tool = os.path.join(self.d, 'beta', '.local', 'bin', 'hello')
		os.makedirs(os.path.dirname(tool))
		with open(tool, 'w') as f:
			f.write('#!/bin/sh\necho from-local-bin\n')
		os.chmod(tool, 0o755)
		self.assertIn('from-local-bin', self.on('beta', 'hello').stdout)

	def test_put_and_get(self):
		src = os.path.join(self.d, 'file.txt')
		with open(src, 'w') as f:
			f.write('data\n')
		r = self.on('alpha', 'put', src, '~/in/')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('same as local', r.stdout)
		out = os.path.join(self.d, 'back')
		r = self.on('alpha', 'get', '~/in/file.txt', out + '/')
		self.assertEqual(r.returncode, 0, r.stderr)
		with open(os.path.join(out, 'file.txt')) as f:
			self.assertEqual(f.read(), 'data\n')

	def test_one_source_takes_the_new_name(self):
		src = os.path.join(self.d, 'one.txt')
		with open(src, 'w') as f:
			f.write('one\n')
		r = self.on('alpha', 'put', src, '~/named/renamed.txt')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('renamed.txt', r.stdout)
		self.assertIn('same as local', r.stdout)
		# Onto a folder that exists it goes inside, as with cp; -t may come before the host.
		self.assertEqual(self.on('-t', '20', 'alpha', 'put', src, '~/named').returncode, 0)
		got = os.path.join(self.d, 'got.txt')
		r = self.on('alpha', 'get', '~/named/renamed.txt', got)
		self.assertEqual(r.returncode, 0, r.stderr)
		with open(got) as f:
			self.assertEqual(f.read(), 'one\n')
		self.assertEqual(self.on('alpha', 'cat ~/named/one.txt').stdout, 'one\n')
		self.assertEqual([n for n in os.listdir(self.d) if n.startswith('.on.')], [])

	def test_many_prefixes_and_unreachable(self):
		r = self.on('alpha,beta,down', 'echo hi')
		self.assertIn('alpha: hi', r.stdout)
		self.assertIn('beta: hi', r.stdout)
		self.assertIn('down: unreachable', r.stdout)
		self.assertEqual(r.returncode, 255)

	def test_agent_socket_falls_back_to_the_keyring(self):
		import socket

		run = os.path.join(self.d, 'run')
		os.makedirs(os.path.join(run, 'keyring'), exist_ok=True)
		sock = os.path.join(run, 'keyring', 'ssh')
		s = socket.socket(socket.AF_UNIX)
		s.bind(sock)
		self.addCleanup(s.close)
		env = {k: v for k, v in os.environ.items() if k != 'SSH_AUTH_SOCK'}
		env.update(ON_HOSTS=self.hosts, XDG_RUNTIME_DIR=run)

		def agent():
			cmd = [sys.executable, BIN, 'alpha', 'echo $SSH_AUTH_SOCK']
			return subprocess.run(cmd, env=env, capture_output=True, text=True, check=False).stdout.strip()

		self.assertEqual(agent(), sock)
		env['SSH_AUTH_SOCK'] = self.hosts  # an existing path is kept
		self.assertEqual(agent(), self.hosts)

	def test_timeout_and_unknown(self):
		self.assertEqual(self.on('beta', '-t', '0.5', 'sleep 5').returncode, 124)
		self.assertIn('unknown host', self.on('nope', 'true').stderr)


if __name__ == '__main__':
	unittest.main()
