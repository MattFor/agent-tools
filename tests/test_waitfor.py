import os
import runpy
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'waitfor')


def later(delay, fn, *args):
	t = threading.Timer(delay, fn, args)
	t.start()
	return t


def write(path, text, mode='w'):
	with open(path, mode) as f:
		f.write(text)


class Waitfor(unittest.TestCase):
	def setUp(self):
		self.d = tempfile.mkdtemp()

	def run_waitfor(self, *args):
		return subprocess.run([sys.executable, BIN, *args], check=False, capture_output=True, text=True)

	def test_http_and_port_after_delay(self):
		with socket.socket() as s:
			s.bind(('127.0.0.1', 0))
			port = s.getsockname()[1]
		code = 'import time, http.server as h; time.sleep(0.8); '
		code += f'h.test(h.SimpleHTTPRequestHandler, port={port}, bind="127.0.0.1")'
		srv = subprocess.Popen(
			[sys.executable, '-c', code], cwd=self.d, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT
		)
		try:
			url = f'http://127.0.0.1:{port}/missing'
			r = self.run_waitfor('-t', '10', '-i', '0.2', 'http', url)
			self.assertEqual(r.returncode, 0, r.stderr)
			self.assertIn('answered 404', r.stdout)
			self.assertEqual(self.run_waitfor('-t', '5', 'http', url, '404').returncode, 0)
			r = self.run_waitfor('-t', '5', 'port', str(port))
			self.assertEqual(r.returncode, 0, r.stderr)
			self.assertIn(f'127.0.0.1:{port} is open', r.stdout)
			r = self.run_waitfor('-t', '0.5', 'http', url, '200')
			self.assertEqual(r.returncode, 124)
			self.assertIn('answered 404', r.stderr)
		finally:
			srv.kill()
			srv.wait()

	def test_file_and_command(self):
		p = os.path.join(self.d, 'out')
		later(0.4, write, p, '')
		t = later(0.8, write, p, 'x')
		r = self.run_waitfor('-t', '5', '-i', '0.1', 'file', p)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('has 1 bytes', r.stdout)
		t.join()
		q = os.path.join(self.d, 'flag')
		later(0.4, write, q, 'y')
		r = self.run_waitfor('-t', '5', '-i', '0.1', '--', 'sh', '-c', f'test -s {q}')
		self.assertEqual(r.returncode, 0, r.stderr)
		# One argument is a shell string.
		r = self.run_waitfor('-t', '5', '-i', '0.1', '--', f'cat {q} | grep -q y')
		self.assertEqual(r.returncode, 0, r.stderr)
		r = self.run_waitfor('-t', '0.3', '-i', '0.1', '--', f'cat {q} | grep -q nope')
		self.assertEqual(r.returncode, 124)
		self.assertIn('grep -q nope exited 1', r.stderr)
		self.assertEqual(self.run_waitfor('-t', '5', '--', 'no-such-command-xyz').returncode, 2)

	def test_log(self):
		p = os.path.join(self.d, 'log')
		write(p, 'starting\nready on 8080\n')
		r = self.run_waitfor('-t', '2', 'log', p, r'ready on \d+')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('ready on 8080', r.stdout)
		later(0.4, write, p, 'still going\nERROR boom\n', 'a')
		r = self.run_waitfor('-t', '5', '-i', '0.1', 'log', p, '^ERROR')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('ERROR boom', r.stdout)

	def test_tail(self):
		p = os.path.join(self.d, 'log')
		write(p, 'one\ntwo\nthree\n')
		r = self.run_waitfor('log', p, 'one', '--tail', '2')
		self.assertEqual(r.stdout.splitlines()[:2], ['two', 'three'])
		r = self.run_waitfor('-t', '0.3', 'log', p, 'never', '--tail', '1')
		self.assertEqual((r.returncode, r.stdout), (124, 'three\n'))

	def test_task(self):
		tasks = os.path.join(self.d, f'claude-{os.getuid()}', '-home-me', 'session', 'tasks')
		os.makedirs(tasks)
		env = {**os.environ, 'CLAUDE_CODE_TMPDIR': self.d}

		def run(*args):
			return subprocess.run(
				[sys.executable, BIN, '-t', '0.3', 'task', *args], env=env, check=False, capture_output=True, text=True
			)

		self.assertIn('no output file', run('babc123').stderr)
		write(os.path.join(tasks, 'babc123.output'), 'building\n')
		r = run('babc123')
		self.assertEqual(r.returncode, 124)
		self.assertIn('still runs', r.stderr)
		write(os.path.join(tasks, 'babc123.output'), 'done\n[exited with code 0]\n', 'a')
		r = run('babc123', '--tail', '2')
		self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, 'done'), r.stderr)
		write(os.path.join(tasks, 'bad.output'), '[exited with code 3]\n')
		self.assertEqual(run('bad').returncode, 1)
		self.assertEqual(run('../x').returncode, 2)

	def test_pause_grows_with_the_wait(self):
		pause = runpy.run_path(BIN)['pause']
		self.assertEqual([pause(s) for s in (0, 10, 60, 200, 7200)], [0.5, 0.5, 3, 10, 10])

	def test_timeout(self):
		r = self.run_waitfor('-t', '0.5', 'file', os.path.join(self.d, 'never'))
		self.assertEqual(r.returncode, 124)
		self.assertIn('does not exist', r.stderr)
		self.assertEqual(len(r.stderr.splitlines()), 1)

	def test_proc_never_matches_itself_and_gone(self):
		tag = f'waitfor-tag-{os.getpid()}'
		self.assertEqual(self.run_waitfor('-t', '0.5', 'proc', tag).returncode, 124)
		# The trailing true keeps sh from exec'ing sleep, which would drop the tag; 3 s leaves room on a busy machine.
		p = subprocess.Popen(['sh', '-c', 'sleep 3; true', tag])
		try:
			r = self.run_waitfor('-t', '10', 'proc', tag)
			self.assertEqual(r.returncode, 0, r.stderr)
			# Left unreaped on purpose: a zombie counts as gone.
			r = self.run_waitfor('-t', '10', '-i', '0.1', 'gone', str(p.pid))
			self.assertEqual(r.returncode, 0, r.stderr)
			self.assertIn('is gone', r.stdout)
		finally:
			p.kill()
			p.wait()
		self.assertEqual(self.run_waitfor('-t', '5', 'gone', tag).returncode, 0)

	def test_quiet_and_task_id_is_not_a_process(self):
		r = self.run_waitfor('-q', '-t', '2', '--', 'true')
		self.assertEqual((r.returncode, r.stdout), (0, ''))
		r = self.run_waitfor('-t', '1', 'gone', 'bndyrsvie')
		self.assertEqual(r.returncode, 0)
		self.assertIn('task id', r.stderr)
		# A process name of the same shape that ends during the wait is a plain success.
		p = subprocess.Popen(['sh', '-c', 'sleep 3; true', 'bqzwtest1'])
		try:
			r = self.run_waitfor('-t', '10', '-i', '0.1', 'gone', 'bqzwtest1')
			self.assertEqual((r.returncode, r.stderr), (0, ''))
		finally:
			p.kill()
			p.wait()

	def test_log_text_cannot_drive_the_terminal(self):
		path = os.path.join(self.d, 'esc.log')
		write(path, 'ready \x1b]52;c;UFdORUQ=\x07\n')
		r = self.run_waitfor('log', path, 'ready')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('ready ␛]52;c;UFdORUQ=␇', r.stdout)
		r = self.run_waitfor('-t', '0.2', 'log', path, 'never')
		self.assertNotIn('\x1b', r.stderr)

	def test_ci_run_new_and_failed_job_log(self):
		# A fake gh: run 7 failed; its job log ends in cleanup lines after the error.
		bin_dir = os.path.join(self.d, 'bin')
		os.makedirs(bin_dir)
		run = '{"databaseId":7,"status":"completed","conclusion":"failure","url":"u7","workflowName":"CI","createdAt":"2020-01-01T00:00:00Z"}'
		run8 = run.replace('7', '8').replace('"completed","conclusion":"failure"', '"in_progress","conclusion":""')
		log = '2026-12-19T10:00:00Z compile \\033[31mred\\033[0m \\033]52;c;UFdORUQ=\\007\\n2026-12-19T10:00:01Z ##[error]boom\\nPost job cleanup.\\nnoise'
		write(
			os.path.join(bin_dir, 'gh'),
			'#!/bin/sh\n'
			'case "$*" in\n'
			'  "run view 7 --json jobs"*) echo \'{"jobs":[{"databaseId":70,"name":"lint","conclusion":"failure"}]}\' ;;\n'
			'  "run view 8 --json jobs"*) echo \'{"jobs":[{"databaseId":70,"name":"lint","conclusion":"failure"}]}\' ;;\n'
			f"  \"run view 8\"*) echo '{run8}' ;;\n"
			f"  \"run view 7\"*) echo '{run}' ;;\n"
			f"  \"run list\"*) echo '[{run}]' ;;\n"
			f'  *"jobs/70/logs"*) printf "{log}" ;;\n'
			'  *) exit 1 ;;\n'
			'esac\n',
		)
		os.chmod(os.path.join(bin_dir, 'gh'), 0o755)
		env = {**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}'}

		def wf(*args):
			return subprocess.run([sys.executable, BIN, *args], check=False, capture_output=True, text=True, env=env)

		r = wf('-t', '5', 'ci', '-R', 'o/r', '--run', '7')
		self.assertEqual(r.returncode, 1, r.stderr)
		self.assertIn('failure u7 CI', r.stdout)
		self.assertIn('##[error]boom', r.stdout)
		self.assertNotIn('noise', r.stdout)
		self.assertIn('compile red ␛]52;c;UFdORUQ=␇', r.stdout)
		# A failed job ends the wait while its run still goes on.
		r = wf('-t', '5', 'ci', '-R', 'o/r', '--run', '8', '--fail-fast')
		self.assertEqual(r.returncode, 1, r.stderr)
		self.assertIn('in_progress u8 CI', r.stdout)
		self.assertIn('##[error]boom', r.stdout)
		# The only run is older than waitfor itself.
		r = wf('-t', '1', '-i', '0.2', 'ci', '-R', 'o/r', '--new', 'abc123')
		self.assertEqual(r.returncode, 124)
		self.assertIn('no new runs', r.stderr)


if __name__ == '__main__':
	unittest.main()
