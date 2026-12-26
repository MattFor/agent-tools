import glob
import os
import re
import subprocess
import tempfile
import tomllib
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
FILES = sorted(glob.glob('agents/**/scout.*', root_dir=ROOT, recursive=True))


def parse(path):
	"""(description, prompt) of one definition."""
	with open(os.path.join(ROOT, path), encoding='utf-8') as f:
		text = f.read()
	if path.endswith('.toml'):
		data = tomllib.loads(text)
		return data['description'], (data.get('developer_instructions') or data['instructions']).strip()
	_, head, body = text.split('---\n', 2)
	return re.search(r'^description: "(.*)"$', head, re.MULTILINE)[1], body.strip()  # type: ignore[index]


class Agents(unittest.TestCase):
	def test_every_agent_gets_the_same_scout(self):
		self.assertEqual(len(FILES), 6)
		self.assertEqual(len({parse(f) for f in FILES}), 1)

	def test_install_links_only_agents_that_are_set_up_and_keeps_other_files(self):
		with tempfile.TemporaryDirectory() as home:
			os.makedirs(f'{home}/.claude')
			os.makedirs(f'{home}/.codex/agents')
			with open(f'{home}/.codex/agents/scout.toml', 'w', encoding='utf-8') as f:
				f.write('own')
			env = {**os.environ, 'HOME': home}
			r = subprocess.run([f'{ROOT}/install', '--agents'], check=True, env=env, capture_output=True, text=True)
			self.assertTrue(
				os.path.samefile(f'{home}/.claude/agents/scout.md', f'{ROOT}/agents/claude/agents/scout.md')
			)
			with open(f'{home}/.codex/agents/scout.toml', encoding='utf-8') as f:
				self.assertEqual(f.read(), 'own')
			self.assertIn('left alone', r.stdout)
			self.assertFalse(os.path.exists(f'{home}/.vibe'))
			self.assertFalse(os.path.exists(f'{home}/.local'))


if __name__ == '__main__':
	unittest.main()
