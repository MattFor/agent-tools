import os
import platform
import struct
import subprocess
import sys
import tempfile
import time
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'postmortem')
WIDE = platform.machine() not in ('x86_64', 'i386', 'i686') and struct.calcsize('P') == 8
FMT = '<h2xi32s4s32s256shhqqq4i20x4x' if WIDE else '<h2xi32s4s32s256shhiii4i20x'


def rec(typ, t, user='', line='', host=''):
	return struct.pack(FMT, typ, 1, line.encode(), b'', user.encode(), host.encode(), 0, 0, 0, int(t), 0, 0, 0, 0, 0)


def touch(path, t, data=b'x\n'):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'wb') as f:
		f.write(data)
	os.utime(path, (t, t))


def utc(t):
	return time.strftime('%Y-%m-%d_%H:%M:%S', time.gmtime(t)) + f'.{int(t % 1 * 100000):05d}'


class Postmortem(unittest.TestCase):
	def setUp(self):
		self.d = tempfile.mkdtemp()
		self.t1 = int(time.time()) - 400 * 86400  # the next boot; before this machine's own boot, however long it is up
		self.t0 = self.t1 - 7200

	def run_pm(self, records, *args):
		with open(f'{self.d}/wtmp', 'wb') as f:
			f.write(b''.join(records))
		env = {**os.environ, 'HOME': f'{self.d}/home', 'PATH': os.defpath}  # no transcript on PATH
		cmd = [sys.executable, BIN, '--wtmp', f'{self.d}/wtmp', '--logdir', f'{self.d}/log', *args]
		return subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)

	def test_crash(self):
		t1, d = self.t1, self.d
		t9 = t1 - 3 * 3600  # the machine died hours before the next boot
		t0 = t1 - 6 * 3600
		touch(f'{d}/a/last', t9 - 300)
		touch(f'{d}/a/note.log', t9 - 310, b'line one\nline two\n' * 4 + b'\0' * 40)
		touch(f'{d}/a/cache.bin', t9 - 305, b'\0' * 1000)
		touch(f'{d}/b/backup', t9 - 20)
		svc = f'{utc(t9 - 100)} service still fine\n{utc(t1 + 0.5)} started again\n'
		touch(f'{d}/log/svc/current', t1 + 1, svc.encode())
		kern = f'{utc(t9 - 280)} kern.err: nvme nvme0: I/O 12 QID 3 timeout, reset controller\n'
		chatty = ''.join(
			f'{utc(t9 - 250 + i)} daemon.notice: chatty: peer {chr(97 + i % 26)}{chr(97 + i // 26)} now at 10.0.0.{i}\n'
			for i in range(45)
		)
		spam = ''.join(
			f'{utc(t9 - 60 + i)} auth.err: elogind[{100 + i}]: elogind is already running\n' for i in range(3)
		)
		touch(f'{d}/log/socklog/everything/current', t1 + 1, (kern + chatty + spam).encode())
		touch(f'{d}/home/.xsession-errors.old', t9 - 290, b'app: ok\n' * 8 + b'\0' * 28)
		records = [
			rec(2, t0, 'reboot', '~'),
			rec(7, t0 + 60, 'me', 'pts/3', 'tmux(1).%4'),
			rec(7, t0 + 70, 'me', 'pts/4', 'tmux(1).%5'),
			rec(8, t0 + 80, '', 'pts/4'),
			rec(2, t1, 'reboot', '~'),
		]
		r = self.run_pm(records, '--scan', f'{d}/a', '--scan', f'{d}/b')
		out = r.stdout
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('no shutdown record', out)
		self.assertIn('open at the end: me pts/3 tmux(1).%4', out)
		self.assertNotIn('pts/4', out, 'a login that ended is not open')
		self.assertIn(f'{d}/a stopped 4m40s before the last write elsewhere', out)
		self.assertIn('note.log: text ending in 40 zero bytes', out)
		self.assertIn('cache.bin: all zero bytes', out)
		self.assertIn('service svc: last line', out)
		self.assertIn('service still fine', out)
		self.assertNotIn('started again', out, 'a line from the next boot is not shown')
		self.assertIn('x3 from', out)
		self.assertIn('before the last write at', out)
		self.assertIn('kern.err: nvme nvme0', out, 'a kernel line outlives newer notices')
		self.assertIn('7 older messages left out', out)
		self.assertIn('.xsession-errors.old: last written', out)
		self.assertIn('text ending in 28 zero bytes', out)

	def test_clean_shutdown_and_stray_boot_record(self):
		t0, t1 = self.t0, self.t1
		records = [
			rec(2, t0, 'reboot', '~'),
			rec(2, time.time() + 86400 * 3650, 'reboot', '~'),  # stray, time in the future
			rec(1, t1 - 5, 'shutdown', '~~'),
			rec(2, t1, 'reboot', '~'),
		]
		out = self.run_pm(records, '--scan', f'{self.d}/none').stdout
		self.assertIn(f'started {time.strftime("%F %H:%M:%S", time.localtime(t0))}', out)
		self.assertIn('clean shutdown at', out)

	def test_too_few_boots(self):
		r = self.run_pm([rec(2, self.t0, 'reboot', '~')], '-b', '3')
		self.assertNotEqual(r.returncode, 0)
		self.assertIn('no boot -3', r.stderr)


if __name__ == '__main__':
	unittest.main()
