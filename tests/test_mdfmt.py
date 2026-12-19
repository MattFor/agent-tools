import json
import os
import subprocess
import sys
import tempfile
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'mdfmt')

# TABLE_OUT is what the IntelliJ IDEA 2026.3 formatter (`idea format -allowDefaults`) printed; BLOCKS_OUT follows its
# rules, except that it never joins or wraps paragraph lines.
TABLE_IN = """# T

| lab | topic | on Delta |
|---|:---:|--:|
| 1 | Preprocessing (Titanic) | V1 |
| 3 | KNN | V2, late slot (17.11) |
| ż | zażółć gęślą | x |

Text.
"""
TABLE_OUT = """# T

| lab |          topic          |              on Delta |
|-----|:-----------------------:|----------------------:|
| 1   | Preprocessing (Titanic) |                    V1 |
| 3   |           KNN           | V2, late slot (17.11) |
| ż   |      zażółć gęślą       |                     x |

Text.
"""
BLOCKS_IN = """# Title
Text right after heading.
## Sub
* star item
+ plus item
- dash item
    - nested 4
1) one



Three blank lines above.
>quote
lazy line
Para
| a | b |
|---|---|
| `x\\|y` | longer cell |
after table
```
| not | a table |
```
after code
"""
BLOCKS_OUT = """# Title

Text right after heading.

## Sub

* star item

+ plus item

- dash item
    - nested 4

1) one

Three blank lines above.

> quote
> lazy line
> Para

| a      | b           |
|--------|-------------|
| `x\\|y` | longer cell |

after table

```
| not | a table |
```

after code
"""
KEEP = """---
title: x
tags: [a]
---

# Note

One sentence per line.
Second sentence stays on its own line.

- item
  continued
- item two
"""


class Mdfmt(unittest.TestCase):
	def run_mdfmt(self, *args, stdin=''):
		return subprocess.run([sys.executable, BIN, *args], check=False, input=stdin, capture_output=True, text=True)

	def test_table_matches_jetbrains(self):
		self.assertEqual(self.run_mdfmt(stdin=TABLE_IN).stdout, TABLE_OUT)

	def test_blocks(self):
		self.assertEqual(self.run_mdfmt(stdin=BLOCKS_IN).stdout, BLOCKS_OUT)

	def test_idempotent_and_keeps_layout(self):
		for text in (TABLE_OUT, BLOCKS_OUT, KEEP):
			self.assertEqual(self.run_mdfmt(stdin=text).stdout, text)

	def test_check_and_in_place(self):
		fd, path = tempfile.mkstemp(suffix='.md')
		with os.fdopen(fd, 'w') as f:
			f.write(TABLE_IN)
		r = self.run_mdfmt('--check', path)
		self.assertEqual((r.returncode, r.stdout.strip()), (1, path))
		self.assertEqual(self.run_mdfmt(path).returncode, 0)
		with open(path) as f:
			self.assertEqual(f.read(), TABLE_OUT)
		self.assertEqual(self.run_mdfmt('--check', path).returncode, 0)
		os.remove(path)

	def test_skips_a_file_that_is_not_text(self):
		fd, path = tempfile.mkstemp(suffix='.md')
		data = b'\x00GITCRYPT\x00\x90\xff'
		with os.fdopen(fd, 'wb') as f:
			f.write(data)
		for args in (('--check', path), (path,)):
			r = self.run_mdfmt(*args)
			self.assertEqual((r.returncode, r.stdout), (0, ''))
			self.assertIn('skipped', r.stderr)
		with open(path, 'rb') as f:
			self.assertEqual(f.read(), data)
		os.remove(path)

	def test_hook(self):
		fd, path = tempfile.mkstemp(suffix='.md')
		with os.fdopen(fd, 'w') as f:
			f.write(TABLE_IN)
		event = json.dumps({'tool_name': 'Write', 'tool_input': {'file_path': path}})
		self.assertEqual(self.run_mdfmt('--hook', stdin=event).returncode, 0)
		with open(path) as f:
			self.assertEqual(f.read(), TABLE_OUT)
		os.remove(path)
		self.assertEqual(self.run_mdfmt('--hook', stdin='not json').returncode, 0)
		other = json.dumps({'tool_input': {'file_path': '/nonexistent/x.py'}})
		self.assertEqual(self.run_mdfmt('--hook', stdin=other).returncode, 0)

	def test_hook_other_agents(self):
		d = tempfile.mkdtemp()
		path = os.path.join(d, 'n.md')
		events = {
			'copilot': {'toolName': 'edit', 'toolArgs': json.dumps({'path': path, 'old_str': 'a'})},
			'codex': {
				'tool_name': 'apply_patch',
				'cwd': d,
				'tool_input': {'input': '*** Begin Patch\n*** Update File: n.md\n'},
			},
			'antigravity': {'toolCall': {'name': 'write_file', 'args': {'Path': path, 'Content': 'x'}}},
			'vibe': {'tool_name': 'write_file', 'tool_input': {'path': path, 'content': 'x'}},
		}
		for agent, event in events.items():
			with open(path, 'w') as f:
				f.write(TABLE_IN)
			r = self.run_mdfmt('--hook', agent, stdin=json.dumps(event))
			self.assertEqual(r.stdout.strip(), '{}' if agent == 'antigravity' else '', agent)
			with open(path) as f:
				self.assertEqual(f.read(), TABLE_OUT, agent)
		with open(path, 'w') as f:
			f.write(TABLE_IN)
		self.run_mdfmt(
			'--hook', 'copilot', stdin=json.dumps({'toolName': 'view', 'toolArgs': json.dumps({'path': path})})
		)
		with open(path) as f:
			self.assertEqual(f.read(), TABLE_IN, 'a read tool must not reformat')


if __name__ == '__main__':
	unittest.main()
