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

	def test_file_names_are_never_tar_options(self):
		d = os.path.join(self.d, 'evil')
		os.makedirs(d)
		names = ['--checkpoint=1', '-dash', 'a b.txt']
		for n in names:
			with open(os.path.join(d, n), 'w') as f:
				f.write(n)
		run = os.path.join(d, 'x.sh')
		with open(run, 'w') as f:
			f.write(f'touch {self.d}/PWNED\n')
		open(os.path.join(d, '--checkpoint-action=exec=sh x.sh'), 'w').close()
		cmd = [sys.executable, BIN, 'alpha', 'put', *sorted(os.listdir(d)), '~/evil/']
		r = subprocess.run(
			cmd, cwd=d, env={**os.environ, 'ON_HOSTS': self.hosts}, capture_output=True, text=True, check=False
		)
		self.assertFalse(os.path.exists(os.path.join(self.d, 'PWNED')))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(r.stdout.count('same as local'), len(os.listdir(d)), r.stdout)
		self.assertEqual(sorted(os.listdir(os.path.join(self.d, 'alpha', 'evil'))), sorted(os.listdir(d)))
		out = os.path.join(self.d, 'evil-back')
		r = self.on('alpha', 'get', '~/evil/-dash', '~/evil/--checkpoint=1', out)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(sorted(os.listdir(out)), ['--checkpoint=1', '-dash'])

	def test_links_as_with_cp(self):
		far = os.path.join(self.d, 'beta', 'links')
		os.makedirs(os.path.join(far, 'bin'))
		for p in (os.path.join(far, 'target'), os.path.join(self.d, 'new'), os.path.join(self.d, 'here')):
			with open(p, 'w') as f:
				f.write(os.path.basename(p))
		os.symlink('target', os.path.join(far, 'link'))
		os.symlink('../target', os.path.join(far, 'bin', 'tool'))
		os.symlink('new', os.path.join(self.d, 'tool'))
		os.symlink('here', os.path.join(self.d, 'here-link'))
		target = os.path.join(far, 'target')
		for dest in ('~/links/link', '~/links/bin', '~/links/bin/'):
			with open(target, 'w') as f:
				f.write('old')
			# SRC is a link too: its file is copied. DEST stays a link and its file gets the content.
			r = self.on('beta', 'put', os.path.join(self.d, 'tool'), dest)
			self.assertEqual(r.returncode, 0, r.stderr)
			self.assertIn('same as local', r.stdout)
			with open(target) as f:
				self.assertEqual(f.read(), 'new')
		self.assertTrue(os.path.islink(os.path.join(far, 'link')))
		self.assertTrue(os.path.islink(os.path.join(far, 'bin', 'tool')))
		r = self.on('beta', 'get', '~/links/link', os.path.join(self.d, 'here-link'))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertTrue(os.path.islink(os.path.join(self.d, 'here-link')))
		with open(os.path.join(self.d, 'here')) as f:
			self.assertEqual(f.read(), 'new')

	def test_several_files_and_a_folder(self):
		far = os.path.join(self.d, 'alpha', 'several')
		folder = os.path.join(self.d, 'folder')
		for p in (os.path.join(far, 'inuse'), folder):
			os.makedirs(p)
		for n in ('one', 'two', 'inuse', 'folder/real'):
			with open(os.path.join(self.d, n), 'w') as f:
				f.write(n)
		os.symlink('real', os.path.join(folder, 'inner'))
		os.symlink('one', os.path.join(self.d, 'one-link'))
		os.symlink('elsewhere', os.path.join(far, 'two'))
		srcs = [os.path.join(self.d, n) for n in ('one', 'one-link', 'folder', 'two')]
		r = self.on('alpha', 'put', *srcs, '~/several')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(r.stdout.count('same as local'), 3, r.stdout)
		self.assertEqual(os.stat(os.path.join(far, 'one')).st_nlink, 1)
		self.assertIn('folder/ 1 files', r.stdout)
		self.assertFalse(os.path.islink(os.path.join(far, 'one-link')))
		# A link in DEST stays, and so does one inside a folder.
		self.assertEqual(os.readlink(os.path.join(far, 'two')), 'elsewhere')
		with open(os.path.join(far, 'elsewhere')) as f:
			self.assertEqual(f.read(), 'two')
		self.assertEqual(os.readlink(os.path.join(far, 'folder', 'inner')), 'real')
		# A folder in the way is left alone.
		r = self.on('alpha', 'put', os.path.join(self.d, 'inuse'), '~/several/')
		self.assertEqual(r.returncode, 1)
		self.assertIn('is a folder', r.stderr)
		self.assertEqual(os.listdir(os.path.join(far, 'inuse')), [])
		self.assertEqual([n for n in os.listdir(far) if n.startswith('.on.')], [])

	def test_a_copy_that_differs_fails(self):
		src = os.path.join(self.d, 'sum.txt')
		with open(src, 'w') as f:
			f.write('data\n')
		tool = os.path.join(self.d, 'alpha', '.local', 'bin', 'sha256sum')
		os.makedirs(os.path.dirname(tool), exist_ok=True)
		with open(tool, 'w') as f:
			f.write('#!/bin/sh\necho "$(printf %064d 0)  sum.txt"\n')
		os.chmod(tool, 0o755)
		self.addCleanup(os.remove, tool)
		r = self.on('alpha', 'put', src, '~/sum.txt')
		self.assertIn('DIFFERS', r.stdout)
		self.assertEqual(r.returncode, 1)

	def test_many_with_output_that_is_not_text(self):
		r = self.on('alpha,beta', "printf '\\377\\n'; exit 4")
		self.assertEqual(r.returncode, 4, r.stderr)
		self.assertIn('alpha: exit 4', r.stdout)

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
		self.assertIn('takes seconds', self.on('beta', '-t', 'x', 'true').stderr)


if __name__ == '__main__':
	unittest.main()
