import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

BIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bin')
BIN = os.path.join(BIN_DIR, 'droid')

# A fake adb: logs every call, then acts on the first rule (from $FAKE_ADB_DB) whose words all occur in the call.
FAKE = """#!@PY@
import json, os, sys
args, db = sys.argv[1:], os.environ['FAKE_ADB_DB']
with open(db + '.log', 'a') as f:
	f.write(json.dumps(args) + '\\n')
line = ' '.join(args)
for r in json.load(open(db)):
	if all(t in line for t in r['args']):
		if 'file' in r:
			with open(args[-1], 'wb') as f:
				f.write(bytes.fromhex(r['file']))
		sys.stdout.buffer.write(bytes.fromhex(r.get('hex', '')))
		sys.stdout.write(r.get('out', ''))
		sys.stderr.write(r.get('err', ''))
		sys.exit(r.get('rc', 0))
"""
PNG = b'\x89PNG\r\n\x1a\n' + b'\0\0\0\rIHDR' + (2).to_bytes(4, 'big') + (3).to_bytes(4, 'big') + b'rest'
ONE = {'args': ['devices'], 'out': 'List of devices attached\nSER1\tdevice\n\n'}
UI = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?><hierarchy rotation="0">
<node index="0" text="" class="android.widget.FrameLayout" content-desc="" bounds="[0,0][1080,2340]">
<node index="0" text="Full backup" resource-id="android:id/title" content-desc="" bounds="[44,185][328,259]" />
<node index="1" text="Do not back up" content-desc="" bounds="[0,2059][540,2072]" />
<node index="2" text="Back up my data" content-desc="" bounds="[540,2059][1080,2072]" />
<node index="3" text="" content-desc="Close &amp; go back" bounds="[10,20][30,40]" /></node></hierarchy>"""
LOGCAT = """12-19 12:00:00.000  4000  4000 I Unity   : Creating OpenGL ES 2.0 context
12-19 12:00:01.000  4000  4020 F libc    : Fatal signal 11 (SIGSEGV), code 1, fault addr 0x0 in tid 4020 (UnityMain)
12-19 12:00:01.100  4100  4100 F DEBUG   : pid: 4000, tid: 4020, name: UnityMain  >>> com.x <<<
12-19 12:00:01.101  4100  4100 F DEBUG   :       #00 pc 0001  /data/app/lib/libunity.so
12-19 12:00:01.200   548   600 I ActivityManager: Process com.x (pid 4000) has died: fg  TOP
12-19 12:00:02.000  5000  5000 E AndroidRuntime: FATAL EXCEPTION: main
12-19 12:00:02.001  5000  5000 E AndroidRuntime: Process: com.other, PID: 5000
12-19 12:00:03.000   548   600 I ActivityManager: Start proc 4200:com.x/u0a1 for activity
12-19 12:00:03.500  4200  4200 E AndroidRuntime: FATAL EXCEPTION: main
12-19 12:00:03.501  4200  4200 E AndroidRuntime: java.lang.IllegalStateException: no save
12-19 12:00:03.600  4200  4200 I Unity   : not a crash line
"""
DUMPSYS = """Packages:
  Package [com.x] (1a2b3c):
    versionCode=13300053 minSdk=14 targetSdk=33
    versionName=1.33.5
    primaryCpuAbi=arm64-v8a
    flags=[ DEBUGGABLE HAS_CODE ALLOW_CLEAR_USER_DATA ]
    installerPackageName=com.android.vending
    User 0: ceDataInode=1 installed=true hidden=false
    User 10: ceDataInode=0 installed=false hidden=false
    User 150: ceDataInode=2 installed=true hidden=false
"""


class Droid(unittest.TestCase):
	def setUp(self):
		self.d = tempfile.mkdtemp()
		self.addCleanup(shutil.rmtree, self.d)
		self.adb = os.path.join(self.d, 'adb')
		with open(self.adb, 'w') as f:
			f.write(FAKE.replace('@PY@', sys.executable))
		os.chmod(self.adb, 0o755)
		# A port nothing listens on: droid then believes it started the server itself.
		with socket.socket() as s:
			s.bind(('127.0.0.1', 0))
			self.port = str(s.getsockname()[1])

	def rules(self, rules, name='local'):
		db = os.path.join(self.d, f'{name}.db')
		with open(db, 'w') as f:
			json.dump(rules, f)
		return db

	def droid(self, *args, rules=(ONE,), stdin=None, **env):
		env = {
			'PATH': os.environ['PATH'],
			'HOME': self.d,
			'ADB': self.adb,
			'FAKE_ADB_DB': self.rules(list(rules)),
			'ANDROID_ADB_SERVER_PORT': self.port,
			**env,
		}
		return subprocess.run(
			[sys.executable, BIN, *args], capture_output=True, text=True, env=env, input=stdin, check=False
		)

	def calls(self, name='local'):
		try:
			with open(os.path.join(self.d, f'{name}.db.log')) as f:
				return [json.loads(x) for x in f]
		except OSError:
			return []

	def test_devices_and_the_server_it_started(self):
		props = {'args': ['SER1', 'getprop'], 'out': 'Pixel 9\n15\narm64-v8a\n'}
		r = self.droid('devices', rules=[props, ONE])
		self.assertEqual((r.returncode, r.stdout), (0, 'SER1  device  Pixel-9  15  arm64-v8a  local\n'), r.stderr)
		self.assertEqual(self.calls()[-1], ['kill-server'])
		os.remove(os.path.join(self.d, 'local.db.log'))
		self.droid('devices', '--keep-server', rules=[props, ONE])
		self.assertNotIn(['kill-server'], self.calls())

	def test_running_server_is_left_alone(self):
		with socket.socket() as s:
			s.bind(('127.0.0.1', 0))
			s.listen()
			r = self.droid('sh', 'echo', 'hi', ANDROID_ADB_SERVER_PORT=str(s.getsockname()[1]))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.calls(), [['devices'], ['-s', 'SER1', 'shell', 'echo hi']])

	def test_config_file_and_missing_adb(self):
		cfg = os.path.join(self.d, 'cfg', 'droid')
		os.makedirs(cfg)
		with open(os.path.join(cfg, 'config'), 'w') as f:
			f.write('# settings\nADB = "$FAKE_DIR/adb"\n')
		env = {'ADB': '', 'XDG_CONFIG_HOME': os.path.join(self.d, 'cfg'), 'FAKE_DIR': self.d, 'PATH': '/nonexistent'}
		r = self.droid('stop', 'com.x', **env)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn(['-s', 'SER1', 'shell', 'am force-stop --user 0 com.x'], self.calls())
		r = self.droid('stop', 'com.x', ADB='', PATH='/nonexistent')
		self.assertEqual(r.returncode, 127)
		self.assertIn('adb not found', r.stderr)

	def test_picking_a_device(self):
		two = {'args': ['devices'], 'out': 'List of devices attached\nSER1\tdevice\nSER2\tdevice\nSER3\toffline\n'}
		r = self.droid('stop', 'com.x', rules=[two])
		self.assertEqual(r.returncode, 2)
		self.assertIn('SER1, SER2', r.stderr)
		self.assertEqual(self.droid('stop', 'com.x', '-s', 'SER2', rules=[two]).returncode, 0)
		self.assertEqual(self.calls()[-2][:2], ['-s', 'SER2'])
		# As with adb, -s may come before the command.
		self.assertEqual(self.droid('-s', 'SER2', 'stop', 'com.x', rules=[two]).returncode, 0)
		self.assertEqual(self.calls()[-2][:2], ['-s', 'SER2'])
		self.assertEqual(self.droid('stop', 'com.x', '-s', 'SER3', rules=[two]).returncode, 1)
		# USB and wireless entries of one phone: the USB one is used.
		twin = 'List of devices attached\nadb-SER1-aB3d._adb-tls-connect._tcp\tdevice\nSER1\tdevice\n'
		r = self.droid('grant', 'com.x', 'CAMERA', 'a.b.C', '--user', '10', rules=[{'args': ['devices'], 'out': twin}])
		self.assertEqual(r.returncode, 0, r.stderr)
		grants = [c[3] for c in self.calls() if c[:1] == ['-s'] and 'pm grant' in c[3]]
		self.assertEqual(
			grants, ['pm grant --user 10 com.x android.permission.CAMERA', 'pm grant --user 10 com.x a.b.C']
		)
		self.assertEqual(self.droid('stop', 'com.x; reboot').returncode, 2)

	def test_ui_and_tap_by_text(self):
		rules = [{'args': ['uiautomator dump'], 'out': UI}, ONE]
		r = self.droid('ui', rules=rules)
		want = '186 222  Full backup\n270 2065  Do not back up\n810 2065  Back up my data\n20 30  Close & go back\n'
		self.assertEqual(r.stdout, want, r.stderr)
		self.assertEqual(self.droid('ui', '^back', rules=rules).stdout, '810 2065  Back up my data\n')
		r = self.droid('tap', '--text', '^back up', rules=rules)
		self.assertEqual((r.returncode, r.stdout), (0, 'tapped 810 2065  Back up my data\n'), r.stderr)
		self.assertIn(['-s', 'SER1', 'shell', 'input tap 810 2065'], self.calls())
		r = self.droid('tap', '--text', 'back up', rules=rules)
		self.assertEqual(r.returncode, 1)
		self.assertIn('matches 2 elements', r.stderr)
		self.assertIn('matches 0 elements', self.droid('tap', '--text', 'nothing', rules=rules).stderr)
		self.assertEqual(self.droid('tap', '5', rules=rules).returncode, 2)

	def test_input(self):
		self.droid('key', 'back', '66', 'KEYCODE_HOME')
		self.droid('type', "it's 5 o'clock")
		self.droid('swipe', '1', '2', '3', '4', '500')
		sent = [c[3] for c in self.calls() if c[:1] == ['-s']]
		keys = ['input keyevent KEYCODE_BACK', 'input keyevent 66', 'input keyevent KEYCODE_HOME']
		self.assertEqual(sent, [*keys, """input text 'it'"'"'s%s5%so'"'"'clock'""", 'input swipe 1 2 3 4 500'])
		self.assertEqual(self.droid('swipe', '1', '2').returncode, 2)

	def test_fps_takes_the_layer_that_drew(self):
		step, t0 = 33333333, 1000000000
		frames = ''.join(f'{t0 + i * step - 5}\t{t0 + i * step}\t{t0 + i * step + 9}\n' for i in range(5))
		waiting = f'{t0}\t{2**63 - 1}\t{t0}\n0\t0\t0\n'
		out = f'== Splash#1\n8333333\n{t0}\t{t0}\t{t0}\n== SurfaceView[com.x/a.B](BLAST)#2\n8333333\n{frames}{waiting}'
		r = self.droid('fps', 'com.x', '0.1', rules=[{'args': ['--latency'], 'out': out}, ONE])
		self.assertEqual(
			r.stdout, '30.0 fps  (5 frames)  display 120.0 Hz  SurfaceView[com.x/a.B](BLAST)#2\n', r.stderr
		)
		r = self.droid('fps', 'com.x', '0.1', rules=[{'args': ['--latency'], 'out': ''}, ONE])
		self.assertEqual(r.returncode, 1)
		self.assertIn('no frames', r.stderr)

	def test_fatal_log_keeps_only_this_app(self):
		rules = [{'args': ['logcat'], 'out': LOGCAT}, {'args': ['pidof'], 'out': ''}, ONE]
		r = self.droid('log', 'com.x', '--fatal', '--since', '60', rules=rules)
		got = [x.split()[2] + ' ' + x.split(': ', 1)[1][:16] for x in r.stdout.splitlines()]
		want = ['4000 Fatal signal 11 ', '4100 pid: 4000, tid: ', '4100       #00 pc 000', '548 Process com.x (p']
		self.assertEqual(got, [*want, '4200 FATAL EXCEPTION:', '4200 java.lang.Illega'], r.stderr)
		self.assertIn('date +%s) - 60', next(c[3] for c in self.calls() if 'logcat' in c[-1]))
		r = self.droid('log', 'com.x', rules=rules)
		self.assertEqual(r.returncode, 1)
		self.assertIn('not running', r.stderr)

	def test_log_cannot_drive_the_terminal(self):
		rules = [{'args': ['pidof'], 'out': '4000'}, {'args': ['logcat'], 'out': 'x \x1b]52;c;UFdORUQ=\x07\n'}, ONE]
		r = self.droid('log', 'com.x', rules=rules)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('x ␛]52;c;UFdORUQ=␇', r.stdout)

	def test_app(self):
		ls = 'drwxrws--- 3 u0_a1 ext_data_rw 4096 2026-01-01 10:00 /sdcard/Android/data/com.x\n'
		rules = [
			{'args': ['dumpsys package'], 'out': DUMPSYS},
			{
				'args': ['pm path'],
				'out': 'package:/data/app/x/base.apk\npackage:/data/app/x/split_config.arm64_v8a.apk\n',
			},
			{'args': ['ls -ld'], 'out': ls},
			ONE,
		]
		r = self.droid('app', 'com.x', '--user', '150', rules=rules)
		rows = dict(x.split(None, 1) for x in r.stdout.splitlines() if not x.startswith('apk'))
		self.assertEqual(rows['version'], '1.33.5 (13300053)', r.stderr)
		self.assertEqual(
			(rows['sdk'], rows['abi'], rows['installer']), ('min 14, target 33', 'arm64-v8a', 'com.android.vending')
		)
		self.assertEqual((rows['debuggable'], rows['allowBackup'], rows['users']), ('yes', 'no', '0, 150'))
		self.assertEqual(rows['storage'], ls.strip())
		self.assertEqual(r.stdout.count('\napk '), 2)
		self.assertIn(['-s', 'SER1', 'shell', 'pm path --user 150 com.x'], self.calls())
		r = self.droid('app', 'com.y', rules=[{'args': ['dumpsys'], 'out': 'Unable to find package: com.y\n'}, ONE])
		self.assertEqual(r.returncode, 1)
		self.assertIn('not installed', r.stderr)

	def files(self, **sizes):
		out = []
		for name, size in sizes.items():
			out.append(os.path.join(self.d, name.replace('_', '.')))
			with open(out[-1], 'wb') as f:
				f.write(b'x' * size)
		return out

	def test_install_checks_the_obb(self):
		base, split, obb = self.files(base_apk=4, split_apk=5, main_7_com_x_obb=300)
		r = self.droid(
			'install', base, split, '--obb', obb, rules=[{'args': ['stat -c %s /sdcard'], 'out': '300\n'}, ONE]
		)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('obb /sdcard/Android/obb/com.x/main.7.com.x.obb 300B', r.stdout)
		self.assertIn(['-s', 'SER1', 'install-multiple', '-r', '--user', '0', base, split], self.calls())
		self.assertIn(['-s', 'SER1', 'push', obb, '/sdcard/Android/obb/com.x/main.7.com.x.obb'], self.calls())
		# The push "worked" but nothing is there, and there is no root to write below the mount.
		r = self.droid('install', base, '--obb', obb, rules=[{'args': ['stat -c %s /sdcard'], 'out': ''}, ONE])
		self.assertEqual(r.returncode, 1)
		self.assertIn('did not arrive', r.stderr)
		self.assertIn(['-s', 'SER1', 'install', '-r', '--user', '0', base], self.calls())
		# A rooted image: the copy below the mount reports the size.
		rules = [{'args': ['stat -c %s /sdcard'], 'out': ''}, {'args': ['su 0 sh -c'], 'out': '300\n'}, ONE]
		self.assertEqual(self.droid('install', '--obb', obb, rules=rules).returncode, 0)
		bad = self.files(data_obb=1)
		self.assertEqual(self.droid('install', '--obb', *bad).returncode, 2)
		self.assertEqual(self.droid('install').returncode, 2)

	def relay_env(self, remote_rules):
		"""No device here; the relay runs its argument with another fake adb that has one."""
		remote = self.rules(remote_rules, 'remote')
		exe = os.path.join(self.d, 'relay')
		with open(exe, 'w') as f:
			f.write(f'#!/bin/sh\nprintf "%s\\n" "$1" >> {exe}.log\nFAKE_ADB_DB={remote} exec sh -c "$1"\n')
		os.chmod(exe, 0o755)
		none = [{'args': ['devices'], 'out': 'List of devices attached\n\n'}]
		# A server that "already runs": a fresh one would be given time to find its devices.
		s = self.enterContext(socket.socket())
		s.bind(('127.0.0.1', 0))
		s.listen()
		port = str(s.getsockname()[1])
		path = BIN_DIR + os.pathsep + os.environ['PATH']
		return {'rules': none, 'DROID_RELAY': exe, 'PATH': path, 'ANDROID_ADB_SERVER_PORT': port}

	def test_relay_runs_the_command_where_the_device_is(self):
		far = {'args': ['devices'], 'out': 'List of devices attached\nFAR1\tdevice\n'}
		env = self.relay_env(
			[{'args': ['shell', 'exit 4'], 'rc': 4}, {'args': ['getprop'], 'out': 'P\n15\narm64-v8a\n'}, far]
		)
		r = self.droid('sh', 'exit', '4', **env)
		self.assertEqual(r.returncode, 4, r.stderr)
		with open(env['DROID_RELAY'] + '.log') as f:
			self.assertIn('DROID_RELAYED=1 exec droid sh exit 4', f.read())
		self.assertIn(['-s', 'FAR1', 'shell', 'exit 4'], self.calls('remote'))
		self.assertEqual(self.droid('devices', **env).stdout, 'FAR1  device  P  15  arm64-v8a  relay\n')
		# The relay itself has no relay: no loop.
		r = self.droid('sh', 'true', DROID_RELAYED='1', **env)
		self.assertEqual(r.returncode, 1)
		self.assertIn('no device', r.stderr)

	def test_relay_carries_files(self):
		far = {'args': ['devices'], 'out': 'List of devices attached\nFAR1\tdevice\n'}
		remote = [
			{'args': ['screencap'], 'hex': PNG.hex()},
			{'args': ['pm path'], 'out': 'package:/data/app/x/base.apk\n'},
			{'args': ['pull'], 'file': b'APK\x00\xff'.hex()},
			{'args': ['stat -c %s /sdcard'], 'out': '300\n'},
			far,
		]
		env = self.relay_env(remote)
		png = os.path.join(self.d, 'shot.png')
		r = self.droid('shot', png, **env)
		self.assertEqual((r.returncode, r.stdout), (0, f'{png} 2x3 {len(PNG)}B\n'), r.stderr)
		with open(png, 'rb') as f:
			self.assertEqual(f.read(), PNG)
		if shutil.which('magick'):
			real = subprocess.run(['magick', '-size', '2x3', 'xc:red', 'png:-'], capture_output=True, check=True).stdout
			env = self.relay_env([{'args': ['screencap'], 'hex': real.hex()}, far])
			r = self.droid('shot', png, '--scale', '200%', **env)
			self.assertEqual((r.returncode, r.stdout.split()[1:2]), (0, ['4x6']), r.stderr)
			env = self.relay_env(remote)
		out = os.path.join(self.d, 'apks')
		r = self.droid('apk', 'com.x', out, **env)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertRegex(r.stdout, r'^[0-9a-f]{64}  base\.apk\n$')
		with open(os.path.join(out, 'base.apk'), 'rb') as f:
			self.assertEqual(f.read(), b'APK\x00\xff')
		base, obb = self.files(base_apk=4, patch_2_com_x_obb=300)
		r = self.droid('install', base, '--obb', obb, '--user', '10', **env)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('installed base.apk', r.stdout)
		self.assertIn('obb /sdcard/Android/obb/com.x/patch.2.com.x.obb 300B', r.stdout)
		sent = next(c for c in self.calls('remote') if 'install' in c)
		self.assertEqual(sent[:6], ['-s', 'FAR1', 'install', '-r', '--user', '10'])
		self.assertEqual(os.path.basename(sent[6]), 'base.apk')


if __name__ == '__main__':
	unittest.main()
