import contextlib
import functools
import glob
import http.server
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'webshot')
PAGE = """<!doctype html><title>t</title>
<script>console.error('boom from page')</script>
<input id="i" value="old"><button id="b" onclick="this.textContent = 'clicked'">click me</button>
<div style="height: 2000px"></div>
"""
# OSC 52 would set the clipboard in tmux; the CR and newline would hide or forge report lines.
EVIL = r"""<!doctype html><script>console.error('A\u001b]52;c;eA==\u0007B\r\u009bC\nsaved: /fake.png')</script>"""
# Stands in for a browser whose sandbox cannot start: it fails unless it gets --no-sandbox.
STUB = """#!/bin/sh
echo "$*" >> "$STUB_LOG"
case " $* " in *" --no-sandbox "*) echo 'stub: second start' >&2; exit 1 ;; esac
echo "$STUB_MSG" >&2
exit 133
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
	def log_message(self, format, *args):
		pass


def png_size(path):
	with open(path, 'rb') as f:
		head = f.read(24)
	assert head[:8] == b'\x89PNG\r\n\x1a\n', head[:8]
	return struct.unpack('>II', head[16:24])


class Webshot(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		if not shutil.which('node'):
			raise unittest.SkipTest('node not found')
		cls.d = tempfile.mkdtemp()
		with open(os.path.join(cls.d, 'index.html'), 'w') as f:
			f.write(PAGE)
		with open(os.path.join(cls.d, 'evil.html'), 'w') as f:
			f.write(EVIL)
		cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=cls.d))
		threading.Thread(target=cls.server.serve_forever, daemon=True).start()
		cls.url = f'http://127.0.0.1:{cls.server.server_address[1]}/'
		probe = cls.run_webshot(cls.url)
		if 'no browser found' in probe.stderr:
			cls.tearDownClass()
			raise unittest.SkipTest(probe.stderr.strip())

	@classmethod
	def tearDownClass(cls):
		cls.server.shutdown()
		cls.server.server_close()
		shutil.rmtree(cls.d)

	@staticmethod
	def run_webshot(*args):
		return subprocess.run(['node', BIN, *args], check=False, capture_output=True, text=True, timeout=60)

	def test_views_make_one_sheet_and_name_the_faults(self):
		with open(os.path.join(self.d, 'wide.html'), 'w') as f:
			f.write(
				'<!doctype html><meta name="viewport" content="width=device-width">'
				'<style>body { margin: 0 }</style><table class="t" style="width: 700px"><tr><td>x</table>'
			)
		out = os.path.join(self.d, 'sheet.png')
		r = self.run_webshot(self.url + 'wide.html', out, '--views', '800x600,phone+dark', '--eval', 'innerHeight')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn(
			f'phone+dark {self.url}wide.html: wide: 700 px in a view of 390 px, widest element: table.t', r.stderr
		)
		self.assertNotIn(f'800x600 {self.url}wide.html: wide:', r.stderr)
		self.assertIn(f'800x600 {self.url}wide.html: 600\n', r.stdout)
		self.assertEqual(png_size(out)[0], 720 + 320 + 2 * 12)

	def test_views_fail_with_the_worst_page_and_bad_usage(self):
		out = os.path.join(self.d, 'half.png')
		r = self.run_webshot(self.url, self.url + 'none.html', out, '--views', '400x300')
		self.assertEqual(r.returncode, 1, r.stderr)
		self.assertIn('none.html: status: 404', r.stderr)
		self.assertTrue(os.path.exists(out))
		self.assertEqual(self.run_webshot(self.url, out, '--views', 'big').returncode, 2)
		self.assertEqual(self.run_webshot(self.url, '--views', 'phone').returncode, 2)
		self.assertEqual(self.run_webshot(self.url, out, '--views', 'phone', '--dark').returncode, 2)

	def test_full_loads_lazy_images(self):
		out = os.path.join(self.d, 'lazy.png')
		self.assertEqual(self.run_webshot(self.url, os.path.join(self.d, 'pic.png'), '--size', '50x70').returncode, 0)
		with open(os.path.join(self.d, 'lazy.html'), 'w') as f:
			f.write('<!doctype html><div style="height: 9000px"></div><img loading="lazy" src="pic.png">')
		seen = 'document.images[0].naturalHeight'
		r = self.run_webshot(self.url + 'lazy.html', out, '--full', '--eval', seen)
		self.assertEqual((r.returncode, r.stdout), (0, '70\n'), r.stderr)

	def test_screenshot_and_report(self):
		out = os.path.join(self.d, 'shot.png')
		r = self.run_webshot(self.url, out, '--size', '800x600')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(png_size(out), (800, 600))
		self.assertIn(f'url: {self.url}\n', r.stderr)
		self.assertIn('status: 200\n', r.stderr)
		self.assertIn('console error: boom from page', r.stderr)

	def test_mobile_full(self):
		out = os.path.join(self.d, 'full.png')
		r = self.run_webshot(self.url, out, '--mobile', '--full')
		self.assertEqual(r.returncode, 0, r.stderr)
		width, height = png_size(out)
		self.assertGreaterEqual(height, 2000 * 3)
		self.assertEqual(width % 3, 0)

	def test_eval(self):
		r = self.run_webshot(
			self.url, '--dark', '--eval', "[document.title, matchMedia('(prefers-color-scheme: dark)').matches]"
		)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(json.loads(r.stdout), ['t', True])

	def test_click_and_type(self):
		r = self.run_webshot(self.url, '--type', '#i', 'new', '--click', '#b', '--eval', '[b.textContent, i.value]')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(json.loads(r.stdout), ['clicked', 'new'])

	def test_click_on_a_page_with_smooth_scrolling(self):
		with open(os.path.join(self.d, 'smooth.html'), 'w') as f:
			f.write(
				'<!doctype html><style>html { scroll-behavior: smooth }</style><div style="height: 5000px"></div>'
				'<button id="b" onclick="this.textContent = \'clicked\'">no</button><div style="height: 5000px"></div>'
			)
		r = self.run_webshot(self.url + 'smooth.html', '--click', '#b', '--eval', 'b.textContent')
		self.assertEqual((r.returncode, r.stdout), (0, '"clicked"\n'), r.stderr)

	def test_attach_leaves_the_running_app_as_it_is(self):
		browser = next(
			(
				p
				for p in (
					*glob.glob(
						os.path.expanduser('~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell')
					),
					shutil.which('chromium'),
					shutil.which('google-chrome'),
				)
				if p
			),
			None,
		)
		if not browser:
			self.skipTest('no browser to attach to')
		profile = tempfile.mkdtemp(dir='/tmp')
		app = subprocess.Popen(
			[
				browser,
				'--headless',
				'--no-sandbox',
				'--remote-debugging-port=0',
				f'--user-data-dir={profile}',
				self.url,
			],
			stdout=subprocess.DEVNULL,
			stderr=subprocess.PIPE,
			text=True,
		)
		try:
			assert app.stderr
			port = next(m[1] for line in app.stderr if (m := re.search(r'listening on ws://127\.0\.0\.1:(\d+)/', line)))
			for _ in range(50):
				r = self.run_webshot('--attach', port, '--match', self.url, '--type', '#i', 'kept')
				if r.returncode == 0:
					break
				time.sleep(0.1)
			out = os.path.join(self.d, 'attached.png')
			r = self.run_webshot('--attach', port, '--match', self.url, out, '--eval', 'i.value')
			self.assertEqual((r.returncode, json.loads(r.stdout or 'null')), (0, 'kept'), r.stderr)
			self.assertGreater(png_size(out)[0], 0)
			r = self.run_webshot('--attach', port, '--match', 'elsewhere')
			self.assertEqual(r.returncode, 3)
			self.assertIn('open pages:', r.stderr)
			self.assertIsNone(app.poll(), 'the app still runs')
		finally:
			app.terminate()
			app.communicate(timeout=20)
			shutil.rmtree(profile, ignore_errors=True)
		r = self.run_webshot('--attach', port)
		self.assertIn('nothing answers DevTools requests', r.stderr)
		for bad in (['--attach', port, self.url, 'x.png'], ['--attach', port, '--dark'], [self.url, '--match', 'x']):
			self.assertEqual(self.run_webshot(*bad).returncode, 2, bad)

	def test_failures(self):
		r = self.run_webshot(self.url + 'missing')
		self.assertEqual(r.returncode, 1, r.stderr)
		self.assertIn('status: 404', r.stderr)
		r = self.run_webshot(self.url, '--click', '#nope')
		self.assertEqual(r.returncode, 3)
		self.assertIn('no element matches', r.stderr)
		r = self.run_webshot(self.url, '--wait-for', '.never', '--timeout', '1')
		self.assertEqual(r.returncode, 3)
		self.assertIn('timed out', r.stderr)
		self.assertEqual(self.run_webshot('--size').returncode, 2)

	def test_control_characters(self):
		# bytes: text mode would turn a lone CR into a newline and hide it
		r = subprocess.run(
			['node', BIN, self.url + 'evil.html', '--eval', r'"a\u009bb\u007fc"'],
			check=False,
			capture_output=True,
			timeout=60,
		)
		self.assertEqual(r.returncode, 0, r.stderr)
		for bad in (b'\x1b', b'\x07', b'\r', '\u009b'.encode(), b'\x7f'):
			self.assertNotIn(bad, r.stderr + r.stdout)
		self.assertIn('console error: A␛]52;c;eA==␇B␍?C saved: /fake.png'.encode(), r.stderr)
		self.assertEqual(json.loads(r.stdout), 'a\x9bb\x7fc', 'escaped, the JSON keeps its value')


class Sandbox(unittest.TestCase):
	"""The browser runs in its sandbox; only a start that fails for want of one is retried without it."""

	@classmethod
	def setUpClass(cls):
		if not shutil.which('node'):
			raise unittest.SkipTest('node not found')
		cls.d = tempfile.mkdtemp()
		cls.stub = os.path.join(cls.d, 'browser')
		with open(cls.stub, 'w') as f:
			f.write(STUB)
		os.chmod(cls.stub, 0o755)

	@classmethod
	def tearDownClass(cls):
		shutil.rmtree(cls.d)

	def start(self, msg):
		log = os.path.join(self.d, 'argv.log')
		with contextlib.suppress(FileNotFoundError):
			os.remove(log)
		env = {**os.environ, 'WEBSHOT_BROWSER': self.stub, 'STUB_LOG': log, 'STUB_MSG': msg}
		r = subprocess.run(
			['node', BIN, 'about:blank'], check=False, capture_output=True, text=True, timeout=60, env=env
		)
		with open(log) as f:
			starts = f.read().splitlines()
		for argv in starts:
			profile = next(a.split('=', 1)[1] for a in argv.split() if a.startswith('--user-data-dir='))
			self.assertFalse(os.path.exists(profile), 'every profile is removed')
		return r, starts

	def test_retries_without_sandbox_only_when_it_cannot_start(self):
		for msg in (
			'[1:1:FATAL:zygote_host_impl_linux.cc(130)] No usable sandbox! ... you can try using --no-sandbox.',
			'[1:1:ERROR:zygote_host_impl_linux.cc(103)] Running as root without --no-sandbox is not supported.',
		):
			r, starts = self.start(msg)
			self.assertEqual(r.returncode, 3, r.stderr)
			self.assertEqual(len(starts), 2, starts)
			self.assertNotIn('--no-sandbox', starts[0].split())
			self.assertNotIn('--remote-debugging-port', starts[0])
			self.assertIn('--no-sandbox', starts[1].split())
			self.assertIn("warning: Chromium's sandbox cannot start here", r.stderr)
			self.assertIn('stub: second start', r.stderr)

	def test_other_failures_are_not_retried(self):
		r, starts = self.start('error while loading shared libraries: libnss3.so')
		self.assertEqual(r.returncode, 3, r.stderr)
		self.assertEqual(len(starts), 1, starts)
		self.assertNotIn('--no-sandbox', starts[0].split())
		self.assertNotIn('sandbox cannot start', r.stderr)
		self.assertIn('libnss3.so', r.stderr)


if __name__ == '__main__':
	unittest.main()
