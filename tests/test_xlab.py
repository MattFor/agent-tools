import os
import re
import shutil
import struct
import subprocess
import sys
import time
import tempfile
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'xlab')
TOOLS = ('Xvfb', 'xdotool', 'xwininfo', 'import', 'magick')
# App args, and a key that makes it exit once focused.
APPS = {'xmessage': (['-default', 'okay', 'xlab test'], 'Return'), 'xterm': (['-e', 'sleep', '60'], 'ctrl+c')}
APP = next((a for a in APPS if shutil.which(a)), None)


def xlab(*args):
	return subprocess.run([sys.executable, BIN, *args], check=False, capture_output=True, text=True)


def xvfb_running(disp):
	for pid in filter(str.isdigit, os.listdir('/proc')):
		try:
			with open(f'/proc/{pid}/cmdline', 'rb') as f:
				args = f.read().split(b'\0')
		except OSError:
			continue
		if os.path.basename(args[0]) == b'Xvfb' and disp.encode() in args:
			return True
	return False


class DisplayFd(unittest.TestCase):
	def test_waits_for_the_newline(self):
		import importlib.machinery
		import importlib.util
		import threading
		import time

		loader = importlib.machinery.SourceFileLoader('xlab_mod', BIN)
		spec = importlib.util.spec_from_loader('xlab_mod', loader)
		assert spec is not None
		mod = importlib.util.module_from_spec(spec)
		loader.exec_module(mod)
		r, w = os.pipe()
		late = []

		def writer():
			# as Xvfb does: the number, then the newline in a second write
			os.write(w, b'93')
			time.sleep(0.3)
			try:
				os.write(w, b'\n')
			except OSError as e:
				late.append(e)
			os.close(w)

		t = threading.Thread(target=writer)
		t.start()
		got = mod.read_line(r, 5)
		os.close(r)
		t.join()
		self.assertEqual(got, b'93')
		self.assertEqual(late, [])
		r, w = os.pipe()
		os.close(w)
		self.assertEqual(mod.read_line(r, 5), b'')
		os.close(r)


@unittest.skipUnless(shutil.which('Xvfb') and shutil.which('xdotool'), 'needs Xvfb and xdotool')
class Idle(unittest.TestCase):
	def test_idle_drag_scroll_and_user_takes_over(self):
		r = xlab('up', '320x240')
		self.assertEqual(r.returncode, 0, r.stderr)
		disp = r.stdout.split('DISPLAY=')[1].split()[0]
		self.addCleanup(xlab, 'down', disp)
		env = {**os.environ, 'DISPLAY': disp}
		r = xlab('-d', disp, 'input', 'drag', '10', '10', '90', '60', 'scroll', 'down', '2', 'move', '5', '5')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertTrue(xlab('-d', disp, 'idle').stdout.strip().isdigit())
		# Input during the wait belongs to someone else: the steps stop with 3 and the pointer goes back.
		p = subprocess.Popen(
			[
				sys.executable,
				BIN,
				'-d',
				disp,
				'input',
				'--when-idle',
				'0.5',
				'move',
				'40',
				'40',
				'wait',
				'2',
				'move',
				'50',
				'50',
			],
			stderr=subprocess.PIPE,
			text=True,
		)
		time.sleep(1.5)
		subprocess.run(['xdotool', 'mousemove', '7', '9'], env=env, check=True)
		_, err = p.communicate(timeout=10)
		self.assertEqual(p.returncode, 3, err)
		loc = subprocess.run(
			['xdotool', 'getmouselocation', '--shell'], env=env, capture_output=True, text=True, check=False
		)
		self.assertIn('X=5\nY=5\n', loc.stdout)


class Refusals(unittest.TestCase):
	def test_no_input_on_real_display(self):
		r = xlab('input', '-d', ':0', 'click', '1', '1')
		self.assertEqual(r.returncode, 1)
		self.assertIn('refusing', r.stderr)

	def test_real_display_needs_a_user_who_is_idle(self):
		for secs in ('0', '9', 'nan'):
			r = xlab('-d', ':0', 'input', '--when-idle', secs, 'wait', '0')
			self.assertEqual(r.returncode, 2)
			self.assertIn('at least 10 seconds', r.stderr)

	def test_up_display_must_be_private(self):
		r = xlab('up', '640x480', ':5')
		self.assertEqual(r.returncode, 2)
		self.assertIn(':90 or above', r.stderr)

	def test_bad_step(self):
		r = xlab('input', '-d', ':99', 'click', '1')
		self.assertEqual(r.returncode, 2)


@unittest.skipUnless(all(map(shutil.which, TOOLS)) and APP, f'needs {", ".join(TOOLS)} and xmessage or xterm')
class EndToEnd(unittest.TestCase):
	def test_up_win_input_shot_down(self):
		r = xlab('up', '640x480')
		self.assertEqual(r.returncode, 0, r.stderr)
		env = dict(os.environ)
		for line in r.stdout.splitlines():
			k, v = line.removeprefix('export ').split('=', 1)
			env[k] = v
		disp = env['DISPLAY']
		self.addCleanup(xlab, 'down', disp)
		self.assertGreaterEqual(int(disp[1:]), 90)
		self.assertTrue(xvfb_running(disp))

		assert APP is not None  # the class is skipped without one
		args, quit_key = APPS[APP]
		app = subprocess.Popen([APP, '-title', 'xlab-test', *args], env=env, stderr=subprocess.DEVNULL)
		self.addCleanup(app.kill)
		r = xlab('-d', disp, 'win', 'xlab-test', '-t', '10')
		self.assertEqual(r.returncode, 0, r.stderr)
		wid, geom, title = r.stdout.split(maxsplit=2)
		self.assertEqual(title.strip(), 'xlab-test')
		m = re.fullmatch(r'\d+x\d+([+-]\d+)([+-]\d+)', geom)
		assert m, geom
		x, y = map(int, m.groups())

		r = xlab('input', '-d', disp, '-w', wid, 'click', '5', '6')
		self.assertEqual(r.returncode, 0, r.stderr)
		loc = subprocess.run(
			['xdotool', 'getmouselocation', '--shell'], check=False, env=env, capture_output=True, text=True
		).stdout
		self.assertIn(f'X={x + 5}\nY={y + 6}\n', loc)

		png = os.path.join(self.enterContext(tempfile.TemporaryDirectory()), 's.png')
		r = xlab('shot', '-d', disp, '-w', 'xlab-test', '--crop', '30x20+1+2', png)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn(' 30x20 ', r.stdout)
		with open(png, 'rb') as f:
			head = f.read(24)
		self.assertEqual(head[:8], b'\x89PNG\r\n\x1a\n')
		self.assertEqual(struct.unpack('>II', head[16:24]), (30, 20))
		# The window as the first word, as agents write it; --settle returns once two frames match.
		r = xlab('shot', '-d', disp, '--settle', 'root', png)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn(' 640x480 ', r.stdout)
		self.assertEqual(xlab('shot', '-d', disp, '-w', 'root', 'root', png).returncode, 2)

		r = xlab('input', '-d', disp, '-w', wid, 'focus', 'key', quit_key)
		self.assertEqual(r.returncode, 0, r.stderr)
		app.wait(5)

		self.assertEqual(xlab('-d', disp, 'win', 'xlab-test', '-t', '0.3').returncode, 124)
		r = xlab('down', disp)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertFalse(xvfb_running(disp))


if __name__ == '__main__':
	unittest.main()
