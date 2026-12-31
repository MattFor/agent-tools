import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'transcript')
SID = '11111111-2222-3333-4444-555555555555'
CODEX_SID = '01a1e138-2dbd-7971-b4cd-b00000000001'
COPILOT_SID = '95c8e34d-86ff-4f59-8ceb-b5d1a816a3e2'
VIBE_SID = '1e846c53-71bc-d220-787d-27387bbd2358'


def write_json(path, data):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'w') as f:
		json.dump(data, f)


def jsonl(path, rows):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'w') as f:
		f.writelines(json.dumps(r) + '\n' for r in rows)


class Transcript(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		d = cls.d = tempfile.mkdtemp()
		t = '2026-11-20T10:00:00.000Z'
		jsonl(
			f'{d}/claude/projects/-work/{SID}.jsonl',
			[
				{
					'type': 'user',
					'timestamp': t,
					'cwd': '/work',
					'message': {'role': 'user', 'content': 'deploy the site'},
				},
				{
					'type': 'user',
					'timestamp': t,
					'message': {'role': 'user', 'content': '<system-reminder>noise deploy</system-reminder>'},
				},
				{
					'type': 'assistant',
					'timestamp': t,
					'message': {
						'role': 'assistant',
						'content': [
							{'type': 'text', 'text': 'Deploying now.'},
							{
								'type': 'tool_use',
								'id': 'a',
								'name': 'Bash',
								'input': {'command': 'rsync site/ host:/srv'},
							},
						],
					},
				},
				{
					'type': 'user',
					'timestamp': t,
					'message': {
						'role': 'user',
						'content': [{'type': 'tool_result', 'tool_use_id': 'a', 'content': 'sent 12 files'}],
					},
				},
			],
		)
		jsonl(
			f'{d}/codex/sessions/2026/11/20/rollout-2026-11-20T10-00-00-{CODEX_SID}.jsonl',
			[
				{'timestamp': t, 'type': 'session_meta', 'payload': {'id': CODEX_SID, 'cwd': '/repo'}},
				{
					'timestamp': t,
					'type': 'response_item',
					'payload': {
						'type': 'message',
						'role': 'user',
						'content': [{'type': 'input_text', 'text': 'review the parser'}],
					},
				},
				{
					'timestamp': t,
					'type': 'response_item',
					'payload': {
						'type': 'custom_tool_call',
						'name': 'exec',
						'input': 'tools.exec_command({cmd:"cargo test"})',
					},
				},
			],
		)
		jsonl(
			f'{d}/copilot/session-state/{COPILOT_SID}/events.jsonl',
			[
				{'type': 'session.start', 'timestamp': t, 'data': {'context': {'cwd': '/site'}}},
				{'type': 'user.message', 'timestamp': t, 'data': {'content': 'fix the navbar'}},
				{
					'type': 'tool.execution_start',
					'timestamp': t,
					'data': {'toolName': 'bash', 'arguments': {'command': 'npm test'}},
				},
			],
		)

		# Vibe: CURRENT names a generation, whose manifest lists the history chunks in order.
		v = f'{d}/vibe/logs/session/unified/{VIBE_SID}'
		write_json(f'{v}/CURRENT', {'generation': '0000000000000002', 'session_id': VIBE_SID, 'snapshot_sequence': 5})
		# The running turn: records past the snapshot's sequence live only in the journal.
		reply = {'type': 'message', 'role': 'assistant', 'createdAt': 1795475700000}
		jsonl(
			f'{v}/journal/0000000000000001.jsonl',
			[
				{
					'type': 'projection_delta',
					'sequence': 4,
					'payload': {
						'delta': [{'op': 'append_entry', 'entry': {**reply, 'id': 'm1', 'content': 'old copy'}}]
					},
				},
				{
					'type': 'projection_delta',
					'sequence': 6,
					'payload': {
						'delta': [{'op': 'append_entry', 'entry': {**reply, 'id': 'm2', 'content': 'Speed test done.'}}]
					},
				},
			],
		)
		write_json(
			f'{v}/meta.json', {'start_time': '2026-11-23T23:11:43+00:00', 'environment': {'working_directory': '/net'}}
		)
		write_json(f'{v}/generations/0000000000000002/manifest.json', {'projection_state': {'chunks': ['aa', 'bb']}})
		write_json(
			f'{v}/chunks/aa.json',
			[
				{
					'type': 'message',
					'role': 'user',
					'createdAt': 1795475534775,
					'content': [{'type': 'text', 'text': 'check the slow internet'}],
				},
				{'type': 'reasoning', 'createdAt': 1795475534780},
			],
		)
		write_json(
			f'{v}/chunks/bb.json',
			[
				{
					'type': 'message',
					'role': 'assistant',
					'createdAt': 1795475653277,
					'content': [{'type': 'text', 'text': 'Running diagnostics.'}],
				},
				{
					'type': 'effect',
					'createdAt': 1795475653290,
					'detail': {'toolName': 'file_system.bash', 'input': {'command': 'ping -c 5 8.8.8.8'}},
					'state': {'outputText': '5 packets transmitted, 0% loss'},
				},
			],
		)

		# Cursor and Grok logs carry no times but a tag in each typed message.
		cid = 'cccccccc-1111-2222-3333-444444444444'
		jsonl(
			f'{d}/home/.grok/agent-host/projects/home-game/agent-transcripts/{cid}/{cid}.jsonl',
			[
				{
					'role': 'user',
					'message': {
						'content': [
							{
								'type': 'text',
								'text': '<timestamp>Thursday, Dec 17, 2026, 5:20 AM (UTC+1)</timestamp>\n'
								'<user_query>\nport the tower game\n</user_query>',
							}
						]
					},
				},
				{'role': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Reading the notes.'}]}},
			],
		)

	def run_t(self, *args):
		env = {
			**os.environ,
			'HOME': f'{self.d}/home',
			'CLAUDE_CONFIG_DIR': f'{self.d}/claude',
			'CODEX_HOME': f'{self.d}/codex',
			'COPILOT_HOME': f'{self.d}/copilot',
			'VIBE_HOME': f'{self.d}/vibe',
			'TZ': 'UTC',  # times print in local time
		}
		env.pop('CLAUDE_CODE_SESSION_ID', None)
		return subprocess.run([sys.executable, BIN, *args], capture_output=True, text=True, env=env, check=False)

	def test_sessions_all_agents(self):
		out = self.run_t('sessions').stdout
		for want in ('claude', 'codex', 'copilot', 'deploy the site', 'review the parser', 'fix the navbar', '/repo'):
			self.assertIn(want, out)

	def test_sessions_active_at(self):
		now = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(time.time() + 60))
		out = self.run_t('sessions', '--at', now, '--within', '10').stdout
		self.assertIn('deploy the site', out)
		self.assertIn('  last ', out)
		self.assertEqual(self.run_t('sessions', '--at', '2020-01-01 00:00').stdout, '')
		# Written after TIME, as a resumed session is: its last event before TIME counts.
		self.assertIn('last 10:00:00', self.run_t('sessions', '--at', '2026-11-20 10:30').stdout)

	def test_find_skips_injected_context(self):
		out = self.run_t('find', 'deploy', '--role', 'user').stdout
		self.assertIn('deploy the site', out)
		self.assertNotIn('noise', out)

	def test_find_tool_and_result(self):
		self.assertIn('rsync site/', self.run_t('find', 'rsync', '--role', 'tool').stdout)
		self.assertIn('sent 12 files', self.run_t('find', 'sent', '--role', 'result').stdout)
		self.assertIn('cargo test', self.run_t('find', 'cargo', '-a', 'codex').stdout)
		self.assertEqual(self.run_t('find', 'nothing-like-this').returncode, 1)

	def test_vibe_sessions(self):
		self.assertIn('/net  check the slow internet', self.run_t('sessions', '-a', 'vibe').stdout)
		self.assertIn('2026-11-23 23:12  vibe', self.run_t('find', 'slow', '-a', 'vibe').stdout)
		self.assertIn('0% loss', self.run_t('find', 'packets', '--role', 'result').stdout)
		shown = self.run_t('show', VIBE_SID[:8]).stdout
		self.assertIn('Running diagnostics.', shown)
		self.assertIn('Speed test done.', shown, 'a turn still running shows from the journal')
		self.assertNotIn('old copy', shown, 'journal records the snapshot holds are not repeated')
		self.assertIn('--- command\nping -c 5 8.8.8.8', self.run_t('tools', VIBE_SID[:8], '--full').stdout)

	def test_sessions_since_and_raw_show(self):
		self.assertIn('deploy the site', self.run_t('sessions', '--since', '2026-11-20').stdout)
		self.assertEqual(self.run_t('sessions', '--since', '2999-01-01').stdout, '')
		raw = self.run_t('show', 'cccccccc', '--raw').stdout
		self.assertIn('04:20:00 user\nport the tower game\n', raw)

	def test_a_cursor_folder_with_a_dash(self):
		folder = os.path.join(os.path.realpath(self.d), 'my-app')
		os.makedirs(folder)
		slug = re.sub(r'[^A-Za-z0-9]+', '-', folder).strip('-')
		row = {'role': 'user', 'message': {'content': [{'type': 'text', 'text': 'dash'}]}}
		sid = 'dddddddd-1111-2222-3333-444444444444'
		jsonl(f'{self.d}/home/.cursor/projects/{slug}/agent-transcripts/{sid}/{sid}.jsonl', [row])
		self.assertRegex(self.run_t('sessions', '-a', 'cursor').stdout, r'dddddddd  \S*my-app  dash')

	def test_cursor_times_from_the_tag(self):
		self.assertIn(
			'2026-12-17 04:20  cursor  cccccccc  /home/game  port the tower game',
			self.run_t('sessions', '-a', 'cursor').stdout,
		)
		self.assertIn('Reading the notes.', self.run_t('find', 'notes', '-a', 'cursor', '--since', '2026-12-17').stdout)
		self.assertEqual(self.run_t('find', 'notes', '-a', 'cursor', '--since', '2026-12-18').stdout, '')
		self.assertIn('04:20:00 assistant Reading the notes.', self.run_t('show', 'cccccccc').stdout)

	def test_a_project_folder_named_with_a_uuid(self):
		folder = f'{self.d}/claude/projects/-tmp-0ce87dea-1111-4111-8111-111111111111'
		self.addCleanup(shutil.rmtree, folder)
		for n in ('bbbbbbb1', 'bbbbbbb2'):
			msg = {'role': 'user', 'content': f'say "use strict" --version {n}'}
			jsonl(
				f'{folder}/{n}-1111-4111-8111-111111111111.jsonl',
				[
					{'timestamp': 5, 'message': msg},
					{'timestamp': '2026-11-21T10:00:00Z', 'message': 'odd'},
					{'timestamp': '2026-11-21T10:00:00Z', 'cwd': 7, 'message': msg},
				],
			)
		os.symlink('/nonexistent', f'{folder}/bbbbbbb3-1111-4111-8111-111111111111.jsonl')
		r = self.run_t('sessions', '-a', 'claude')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('bbbbbbb1', r.stdout)
		self.assertIn('bbbbbbb2', r.stdout)
		self.assertIn('use strict', self.run_t('show', 'bbbbbbb1').stdout)
		# Terms that JSON escapes, or that look like an option of grep.
		self.assertIn('bbbbbbb1', self.run_t('find', '"use strict"').stdout)
		self.assertIn('bbbbbbb1', self.run_t('find', '--', '--version').stdout)

	def test_bad_date_is_a_usage_error(self):
		for args in (('sessions', '--since', 'yesterday'), ('sessions', '--at', 'x'), ('find', 'x', '--since', 'x')):
			r = self.run_t(*args)
			self.assertEqual(r.returncode, 2)
			self.assertIn('YYYY-MM-DD', r.stderr)

	def test_show_and_tools_by_prefix(self):
		out = self.run_t('show', SID[:8]).stdout
		self.assertIn('Deploying now.', out)
		full = self.run_t('tools', COPILOT_SID[:6], '--full').stdout
		self.assertIn('--- command\nnpm test', full)
		self.assertIn('no session', self.run_t('show', 'ffffffff').stderr)

	def test_extra_account_transcripts(self):
		accts = tempfile.mkdtemp()
		self.addCleanup(shutil.rmtree, accts)
		esid = 'eeeeeeee-1111-2222-3333-444444444444'
		jsonl(
			f'{accts}/claude/work/projects/-work/{esid}.jsonl',
			[
				{
					'type': 'user',
					'timestamp': '2026-11-22T10:00:00.000Z',
					'cwd': '/work',
					'message': {'role': 'user', 'content': 'second account work'},
				}
			],
		)
		env = {
			**os.environ,
			'HOME': f'{self.d}/home',
			'CLAUDE_CONFIG_DIR': f'{self.d}/claude',
			'CODEX_HOME': f'{self.d}/codex',
			'COPILOT_HOME': f'{self.d}/copilot',
			'VIBE_HOME': f'{self.d}/vibe',
			'AGENT_ACCOUNTS_DIR': accts,
			'TZ': 'UTC',
		}
		env.pop('CLAUDE_CODE_SESSION_ID', None)
		r = subprocess.run(
			[sys.executable, BIN, 'sessions', '-a', 'claude'], capture_output=True, text=True, env=env, check=False
		)
		self.assertIn('second account work', r.stdout)
		r_only = subprocess.run(
			[sys.executable, BIN, 'sessions', '-a', 'claude', '--account', 'work'],
			capture_output=True,
			text=True,
			env=env,
			check=False,
		)
		self.assertIn('second account work', r_only.stdout)
		self.assertNotIn('deploy the site', r_only.stdout)
		r_show = subprocess.run(
			[sys.executable, BIN, 'show', 'eeeeeeee'], capture_output=True, text=True, env=env, check=False
		)
		self.assertIn('second account work', r_show.stdout)
		# From a session on the extra account, the default account is still ~/.claude.
		os.makedirs(f'{self.d}/home', exist_ok=True)
		os.symlink(f'{self.d}/claude', f'{self.d}/home/.claude')
		r_in = subprocess.run(
			[sys.executable, BIN, 'sessions', '-a', 'claude'],
			capture_output=True,
			text=True,
			env={**env, 'CLAUDE_CONFIG_DIR': f'{accts}/claude/work'},
			check=False,
		)
		self.assertIn('deploy the site', r_in.stdout)
		self.assertIn('second account work', r_in.stdout)


class ControlCharacters(unittest.TestCase):
	"""Escape sequences stored in a transcript (OSC 52 sets the clipboard in tmux) must not reach the terminal."""

	EVIL = 'x\x1b]52;c;ZWNobyBoaQ==\x07\r\u009b2Jy'

	@classmethod
	def setUpClass(cls):
		cls.d = tempfile.mkdtemp()
		t = '2026-11-20T10:00:00.000Z'
		jsonl(
			f'{cls.d}/claude/projects/-evil/{SID}.jsonl',
			[
				{
					'timestamp': t,
					'cwd': '/evil' + cls.EVIL,
					'message': {'role': 'user', 'content': 'marker ' + cls.EVIL},
				},
				{
					'timestamp': 'not a time' + cls.EVIL,
					'message': {
						'role': 'assistant',
						'content': [
							{'type': 'tool_use', 'name': 'Bash' + cls.EVIL, 'input': {'command': 'marker ' + cls.EVIL}},
							{'type': 'tool_use', 'name': 'Other', 'input': {'query': 'marker ' + cls.EVIL}},
						],
					},
				},
				{
					'timestamp': t,
					'message': {'role': 'user', 'content': [{'type': 'tool_result', 'content': 'marker ' + cls.EVIL}]},
				},
			],
		)

	@classmethod
	def tearDownClass(cls):
		shutil.rmtree(cls.d)

	def run_raw(self, *args):
		env = {**os.environ, 'HOME': self.d, 'CLAUDE_CONFIG_DIR': f'{self.d}/claude', 'TZ': 'UTC'}
		for k in ('CLAUDE_CODE_SESSION_ID', 'CODEX_HOME', 'COPILOT_HOME', 'VIBE_HOME'):
			env.pop(k, None)
		# bytes: text mode would turn a lone CR into a newline and hide it
		return subprocess.run([sys.executable, BIN, *args], capture_output=True, env=env, check=False).stdout

	def test_every_command_shows_controls_as_symbols(self):
		for args in (
			('sessions',),
			('find', 'marker'),
			('show', SID[:8]),
			('tools', SID[:8]),
			('tools', SID[:8], '--full'),
		):
			out = self.run_raw(*args)
			self.assertIn(b'marker', out, args)
			for bad in (b'\x1b', b'\x07', b'\r', '\u009b'.encode()):
				self.assertNotIn(bad, out, (args, bad, out))
			self.assertIn('x␛]52;c;ZWNobyBoaQ==␇␍?2Jy'.encode(), out, (args, out))
		full = self.run_raw('tools', SID[:8], '--full').decode()
		self.assertIn('--- command\nmarker x␛', full, 'tabs and newlines stay, so a command can still be copied')


if __name__ == '__main__':
	unittest.main()
