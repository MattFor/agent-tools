import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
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

	def test_leaves_alone_what_is_not_a_table_list_or_paragraph(self):
		fence = '- a\n   - sub\n\n     ```python\n     def a():\n\n\n     x = 1 | 2\n     --|--\n     ```\n'
		kept = (
			fence,
			'$$\na = b\n- c\n\n\n| x |\n$$\n',
			'<!-- a\n# b\n- c\n-->\n',
			'<pre>\n# a\n\n\n- b\n</pre>\n',
			'Born in\n2024. That year\n',
			'Title\n-\n',
			'> # Title\nplain\n',
			'> ```\n> x\n> ```\ntext\n',
			'\ufeff---\ntags:\n- a\n# note\n---\n',
			'    a | b\n    --|--\n',
			'```x``` inline\nnext\n\n- a\n',
		)
		for text in kept:
			self.assertEqual(self.run_mdfmt(stdin=text).stdout, text)
		text = '| a | b |\n|---|---|\n| 1 | 2 |\n## Next | part\n'
		self.assertEqual(self.run_mdfmt(stdin=text).stdout, text.replace('\n##', '\n\n##'))
		self.assertEqual(self.run_mdfmt(stdin='Text\n- a\n1. b\n').stdout, 'Text\n\n- a\n\n1. b\n')

	def test_a_long_line_of_spaces_is_quick(self):
		start = time.monotonic()
		self.run_mdfmt(stdin='a | b\n' + ' ' * 80_000 + 'x\n')
		self.assertLess(time.monotonic() - start, 5)

	def test_keeps_line_ends_mode_and_link(self):
		d = tempfile.mkdtemp()
		self.addCleanup(shutil.rmtree, d)
		path, link = os.path.join(d, 'a.md'), os.path.join(d, 'link.md')
		with open(path, 'wb') as f:
			f.write(b'# T\r\ntext\r\nat 10%\r50%\r\n')
		os.chmod(path, 0o640)
		os.symlink('a.md', link)
		self.assertEqual(self.run_mdfmt(link).returncode, 0)
		with open(path, 'rb') as f:
			self.assertEqual(f.read(), b'# T\r\n\r\ntext\r\nat 10%\r50%\r\n')
		self.assertEqual(os.stat(path).st_mode & 0o777, 0o640)
		self.assertTrue(os.path.islink(link))
		self.assertEqual(sorted(os.listdir(d)), ['a.md', 'link.md'])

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


class WideRow(unittest.TestCase):
	def test_a_row_with_more_cells_than_the_header_stays(self):
		with tempfile.TemporaryDirectory() as d:
			p = os.path.join(d, 'a.md')
			text = '| a | b |\n|---|---|\n| `x | y` | z |\n'
			with open(p, 'w') as f:
				f.write(text)
			subprocess.run([sys.executable, BIN, p], check=True, capture_output=True)
			with open(p) as f:
				self.assertEqual(f.read(), text)


if __name__ == '__main__':
	unittest.main()
