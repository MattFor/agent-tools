import http.server
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'agent-accounts')
IN_2H = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() + 7200))
IN_1H = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() + 3600))


def write_json(path, data):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'w', encoding='utf-8') as f:
		json.dump(data, f)


class AgentAccounts(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.mkdtemp()
		self.home = os.path.join(self.tmp, 'home')
		self.accts = os.path.join(self.home, '.config', 'agent-accounts')
		self.state = os.path.join(self.home, '.local', 'state', 'agent-accounts', 'state.json')
		os.makedirs(os.path.join(self.home, '.claude', 'skills', 's1'), exist_ok=True)
		os.makedirs(os.path.join(self.home, '.claude', 'agents'), exist_ok=True)
		with open(os.path.join(self.home, '.claude', 'CLAUDE.md'), 'w', encoding='utf-8') as f:
			f.write('# rules\n')
		with open(os.path.join(self.home, '.claude', 'settings.json'), 'w', encoding='utf-8') as f:
			f.write('{}\n')
		write_json(
			os.path.join(self.home, '.claude.json'),
			{
				'oauthAccount': {'emailAddress': 'secret@example.com'},
				'mcpServers': {'demo': {'command': 'demo-mcp'}},
				'projects': {self.home: {'disabledMcpServers': ['rea'], 'hasTrustDialogAccepted': True}},
			},
		)

		self.hits = []
		self.replies = {}
		outer = self

		class H(http.server.BaseHTTPRequestHandler):
			def do_GET(self):
				auth = self.headers.get('Authorization', '')
				outer.hits.append((self.path, auth))
				code, headers, body = outer.replies.get((self.path, auth), outer.replies.get(auth, (200, {}, {})))
				self.send_response(code)
				for k, v in headers.items():
					self.send_header(k, v)
				self.end_headers()
				self.wfile.write(json.dumps(body).encode())

			def log_message(self, format, *args):
				pass

		self.srv = http.server.HTTPServer(('127.0.0.1', 0), H)
		threading.Thread(target=self.srv.serve_forever, daemon=True).start()
		self.addCleanup(self.srv.server_close)
		self.addCleanup(self.srv.shutdown)
		self.base_url = f'http://127.0.0.1:{self.srv.server_port}'

	def env(self, extra=None):
		e = {
			**os.environ,
			'HOME': self.home,
			'XDG_CONFIG_HOME': os.path.join(self.home, '.config'),
			'XDG_STATE_HOME': os.path.join(self.home, '.local', 'state'),
			'AGENT_ACCOUNTS_DIR': self.accts,
			'AGENT_ACCOUNTS_STATE': self.state,
			'CLAUDE_USAGE_URL': f'{self.base_url}/claude',
			'CODEX_USAGE_URL': f'{self.base_url}/codex',
			'COPILOT_USAGE_URL': f'{self.base_url}/copilot',
			'DEEPSEEK_BALANCE_URL': f'{self.base_url}/deepseek',
		}
		for k in (
			'CLAUDE_CONFIG_DIR',
			'CODEX_HOME',
			'COPILOT_HOME',
			'GROK_HOME',
			'VIBE_HOME',
			'ANTIGRAVITY_GEMINI_DIR',
			'ANTIGRAVITY_APP_DATA_DIR',
			'AGENT_ACCOUNT',
			'ANTHROPIC_BASE_URL',
			'ANTHROPIC_AUTH_TOKEN',
			'DEEPSEEK_API_KEY',
		):
			e.pop(k, None)
		if extra:
			e.update(extra)
		return e

	def run_cli(self, *args, extra_env=None, input_text=None):
		return subprocess.run(
			[sys.executable, BIN, *args],
			input=input_text,
			capture_output=True,
			text=True,
			env=self.env(extra_env),
			check=False,
		)

	def set_claude_token(self, name, tok):
		d = os.path.join(self.home, '.claude') if name == 'default' else os.path.join(self.accts, 'claude', name)
		write_json(os.path.join(d, '.credentials.json'), {'claudeAiOauth': {'accessToken': tok}})

	def test_single_account_fast_path_no_network(self):
		self.set_claude_token('default', 'tok1')
		r = self.run_cli('env', 'claude', '--auto', '--json')
		self.assertEqual(r.returncode, 0, r.stderr)
		data = json.loads(r.stdout)
		self.assertEqual(data['account'], 'default')
		self.assertEqual(self.hits, [])

	def test_add_sync_preserves_isolation_and_no_oauth_leak(self):
		r = self.run_cli('add', 'claude', 'work', '--label', 'second')
		self.assertEqual(r.returncode, 0, r.stderr)
		d = os.path.join(self.accts, 'claude', 'work')
		self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)
		self.assertTrue(os.path.islink(os.path.join(d, 'CLAUDE.md')))
		self.assertTrue(os.path.islink(os.path.join(d, 'settings.json')))
		with open(os.path.join(d, '.claude.json'), encoding='utf-8') as f:
			cj = json.load(f)
		self.assertEqual(cj['mcpServers'], {'demo': {'command': 'demo-mcp'}})
		self.assertNotIn('oauthAccount', cj)
		self.assertEqual(cj['projects'][self.home]['disabledMcpServers'], ['rea'])

		# Codex, Copilot, Cursor file-store isolation flags.
		os.makedirs(os.path.join(self.home, '.codex'), exist_ok=True)
		os.makedirs(os.path.join(self.home, '.copilot'), exist_ok=True)
		os.makedirs(os.path.join(self.home, '.grok'), exist_ok=True)
		self.assertEqual(self.run_cli('add', 'codex', 'c2').returncode, 0)
		with open(os.path.join(self.accts, 'codex', 'c2', 'config.toml'), encoding='utf-8') as f:
			self.assertIn('cli_auth_credentials_store = "file"', f.read())
		self.assertEqual(self.run_cli('add', 'copilot', 'p2').returncode, 0)
		with open(os.path.join(self.accts, 'copilot', 'p2', 'config.json'), encoding='utf-8') as f:
			self.assertTrue(json.load(f)['storeTokenPlaintext'])
		self.assertEqual(self.run_cli('add', 'cursor', 'g2').returncode, 0)
		with open(os.path.join(self.accts, 'cursor', 'g2', 'config.toml'), encoding='utf-8') as f:
			self.assertIn('hooks = false', f.read())

	def test_claude_auto_switch_only_when_empty_and_no_credits(self):
		self.run_cli('add', 'claude', 'work')
		self.set_claude_token('default', 'tok1')
		self.set_claude_token('work', 'tok2')

		# Default is 100% on 5h, BUT spend credits are enabled with balance -> MUST STAY on default!
		self.replies['Bearer tok1'] = (
			200,
			{},
			{
				'limits': [{'group': 'session', 'percent': 100, 'resets_at': IN_2H}],
				'spend': {'enabled': True, 'balance': {'amount_minor': 500, 'exponent': 2, 'currency': 'USD'}},
			},
		)
		self.replies['Bearer tok2'] = (200, {}, {'limits': [{'group': 'session', 'percent': 0, 'resets_at': IN_2H}]})
		r = self.run_cli('env', 'claude', '--auto', '--json', '--refresh')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(json.loads(r.stdout)['account'], 'default')

		# Default is 100% on 5h AND spend credits are off -> MUST SWITCH to work!
		self.replies['Bearer tok1'] = (
			200,
			{},
			{
				'limits': [{'group': 'session', 'percent': 100, 'resets_at': IN_2H}],
				'spend': {'enabled': False, 'disabled_reason': 'spend_disabled'},
			},
		)
		r = self.run_cli('env', 'claude', '--auto', '--json', '--refresh')
		self.assertEqual(r.returncode, 0, r.stderr)
		data = json.loads(r.stdout)
		self.assertEqual(data['account'], 'work')
		self.assertEqual(data['switched_from'], 'default')
		self.assertEqual(data['env']['CLAUDE_CONFIG_DIR'], os.path.join(self.accts, 'claude', 'work'))

		# Manual override still allows picking default explicitly.
		r = self.run_cli('env', 'claude', '--account', 'default', '--json')
		self.assertEqual(json.loads(r.stdout)['account'], 'default')

		# All exhausted -> picks the one resetting soonest (work resets in 1h < default in 2h).
		self.replies['Bearer tok2'] = (
			200,
			{},
			{'limits': [{'group': 'session', 'percent': 100, 'resets_at': IN_1H}], 'spend': {'enabled': False}},
		)
		r = self.run_cli('env', 'claude', '--auto', '--json', '--refresh')
		data = json.loads(r.stdout)
		self.assertTrue(data['all_exhausted'])
		self.assertEqual(data['account'], 'work')

	def test_claude_rate_limited_probe_does_not_false_switch(self):
		self.run_cli('add', 'claude', 'work')
		self.set_claude_token('default', 'tok1')
		self.set_claude_token('work', 'tok2')
		self.replies['Bearer tok1'] = (429, {'Retry-After': '120'}, {'error': {'type': 'rate_limit_error'}})
		self.replies['Bearer tok2'] = (200, {}, {'limits': [{'group': 'session', 'percent': 0}]})
		r = self.run_cli('env', 'claude', '--auto', '--json', '--refresh')
		self.assertEqual(json.loads(r.stdout)['account'], 'default')

	def test_codex_and_copilot_credits_and_switch(self):
		os.makedirs(os.path.join(self.home, '.codex'), exist_ok=True)
		self.run_cli('add', 'codex', 'c2')
		write_json(
			os.path.join(self.home, '.codex', 'auth.json'), {'tokens': {'access_token': 'ct1', 'account_id': 'a1'}}
		)
		write_json(
			os.path.join(self.accts, 'codex', 'c2', 'auth.json'),
			{'tokens': {'access_token': 'ct2', 'account_id': 'a2'}},
		)
		self.replies['Bearer ct1'] = (
			200,
			{},
			{
				'rate_limit': {'limit_reached': True, 'primary_window': {'used_percent': 100}},
				'credits': {'has_credits': False},
			},
		)
		self.replies['Bearer ct2'] = (
			200,
			{},
			{
				'rate_limit': {'limit_reached': False, 'primary_window': {'used_percent': 10}},
				'credits': {'has_credits': False},
			},
		)
		r = self.run_cli('env', 'codex', '--auto', '--json', '--refresh')
		self.assertEqual(json.loads(r.stdout)['account'], 'c2')

		# Copilot: overage_permitted keeps default; without overage switches to p2.
		os.makedirs(os.path.join(self.home, '.copilot'), exist_ok=True)
		self.run_cli('add', 'copilot', 'p2')
		write_json(os.path.join(self.home, '.copilot', 'config.json'), {'authTokens': {'github.com:u1': 'gt1'}})
		write_json(os.path.join(self.accts, 'copilot', 'p2', 'config.json'), {'authTokens': {'github.com:u2': 'gt2'}})
		self.replies['token gt1'] = (
			200,
			{},
			{'quota_snapshots': {'premium_interactions': {'percent_remaining': 0, 'overage_permitted': True}}},
		)
		self.replies['token gt2'] = (
			200,
			{},
			{'quota_snapshots': {'premium_interactions': {'percent_remaining': 80, 'overage_permitted': False}}},
		)
		self.assertEqual(
			json.loads(self.run_cli('env', 'copilot', '--auto', '--json', '--refresh').stdout)['account'], 'default'
		)
		self.replies['token gt1'] = (
			200,
			{},
			{'quota_snapshots': {'premium_interactions': {'percent_remaining': 0, 'overage_permitted': False}}},
		)
		self.assertEqual(
			json.loads(self.run_cli('env', 'copilot', '--auto', '--json', '--refresh').stdout)['account'], 'p2'
		)

	def test_deepseek_provider_redacts_in_env_and_injects_in_exec(self):
		r = self.run_cli('add', 'claude', 'deepseek', '--provider', 'deepseek', '--label', 'ds')
		self.assertEqual(r.returncode, 0, r.stderr)
		kf = os.path.join(self.accts, 'claude', 'deepseek', '.api-key')
		with open(kf, 'w', encoding='utf-8') as f:
			f.write('ds-secret-key\n')
		os.chmod(kf, 0o600)

		# env MUST NOT leak ANTHROPIC_AUTH_TOKEN to stdout.
		r = self.run_cli('env', 'claude', '--account', 'deepseek', '--json')
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertNotIn('ds-secret-key', r.stdout)
		data = json.loads(r.stdout)
		self.assertEqual(data['env']['ANTHROPIC_BASE_URL'], 'https://api.deepseek.com/anthropic')
		self.assertEqual(data['env']['ANTHROPIC_MODEL'], 'deepseek-flash[1m]')
		self.assertNotIn('ANTHROPIC_AUTH_TOKEN', data['env'])

		# exec MUST inject ANTHROPIC_AUTH_TOKEN into child env and unset conflicting vars.
		r = self.run_cli(
			'exec',
			'claude',
			'--account',
			'deepseek',
			'--',
			sys.executable,
			'-c',
			'import os, json; print(json.dumps({k: os.environ.get(k) for k in ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY", "AGENT_ACCOUNT")}))',
			extra_env={'ANTHROPIC_API_KEY': 'old-key'},
		)
		self.assertEqual(r.returncode, 0, r.stderr)
		got = json.loads(r.stdout)
		self.assertEqual(got['ANTHROPIC_BASE_URL'], 'https://api.deepseek.com/anthropic')
		self.assertEqual(got['ANTHROPIC_AUTH_TOKEN'], 'ds-secret-key')
		self.assertIsNone(got['ANTHROPIC_API_KEY'])
		self.assertEqual(got['AGENT_ACCOUNT'], 'deepseek')

		# Balance check: empty balance marks exhausted, positive balance is usable.
		self.replies['Bearer ds-secret-key'] = (
			200,
			{},
			{'is_available': True, 'balance_infos': [{'currency': 'USD', 'total_balance': '12.50'}]},
		)
		st = json.loads(self.run_cli('status', 'claude', '--account', 'deepseek', '--refresh', '--json').stdout)[0]
		self.assertFalse(st['exhausted'])
		self.assertTrue(st['has_credits'])
		self.replies['Bearer ds-secret-key'] = (
			200,
			{},
			{'is_available': False, 'balance_infos': [{'currency': 'USD', 'total_balance': '0.00'}]},
		)
		st = json.loads(self.run_cli('status', 'claude', '--account', 'deepseek', '--refresh', '--json').stdout)[0]
		self.assertTrue(st['exhausted'])

	def test_exec_retry_on_runtime_limit(self):
		self.run_cli('add', 'claude', 'work')
		self.set_claude_token('default', 'tok1')
		self.set_claude_token('work', 'tok2')
		self.replies['Bearer tok1'] = (200, {}, {'limits': [{'group': 'session', 'percent': 50}]})
		self.replies['Bearer tok2'] = (200, {}, {'limits': [{'group': 'session', 'percent': 10}]})
		script = (
			'import os, sys; '
			'acct = os.environ.get("AGENT_ACCOUNT", "default"); '
			'sys.stderr.write("usage limit reached\\n") if acct == "default" else sys.stdout.write("ok:" + acct + "\\n"); '
			'sys.exit(1 if acct == "default" else 0)'
		)
		r = self.run_cli('exec', 'claude', '--retry-on-limit', '--', sys.executable, '-c', script)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(r.stdout.strip(), 'ok:work')
		# Subsequent call sees default marked exhausted and goes straight to work.
		r2 = self.run_cli('env', 'claude', '--auto', '--json')
		self.assertEqual(json.loads(r2.stdout)['account'], 'work')

	def test_session_owner_lookup(self):
		self.run_cli('add', 'claude', 'work')
		sid = 'aaaaaaaa-1111-2222-3333-444444444444'
		p = os.path.join(self.accts, 'claude', 'work', 'projects', '-tmp', f'{sid}.jsonl')
		os.makedirs(os.path.dirname(p), exist_ok=True)
		with open(p, 'w', encoding='utf-8') as f:
			f.write('{}\n')
		r = self.run_cli('env', 'claude', '--session', 'aaaaaaaa', '--json')
		data = json.loads(r.stdout)
		self.assertEqual(data['account'], 'work')
		self.assertTrue(data['session_owner'])


if __name__ == '__main__':
	unittest.main()
