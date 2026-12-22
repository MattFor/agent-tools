import os
import subprocess
import sys
import tempfile
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'subst')


def block(old, new, path=''):
	return f'{path}\n<<<<<<< SEARCH\n{old}\n=======\n{new}\n>>>>>>> REPLACE\n'


class Subst(unittest.TestCase):
	def setUp(self):
		self.d = tempfile.mkdtemp()
		self.a = os.path.join(self.d, 'a.txt')
		self.b = os.path.join(self.d, 'b.txt')
		for p, t in ((self.a, 'one\n\ttwo\nthree\n'), (self.b, 'x\nx\ny\n')):
			with open(p, 'w', newline='') as f:
				f.write(t)

	def run_subst(self, stdin, *args):
		return subprocess.run([sys.executable, BIN, *args], check=False, input=stdin, capture_output=True, text=True)

	def read(self, p):
		with open(p, newline='') as f:
			return f.read()

	def test_replace_once(self):
		r = self.run_subst(block('\ttwo', '\t2'), self.a)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), 'one\n\t2\nthree\n')

	def test_multi_file_and_atomic(self):
		ok = self.run_subst(block('one', '1', self.a) + block('y', 'z', self.b))
		self.assertEqual(ok.returncode, 0, ok.stderr)
		self.assertEqual(self.read(self.b), 'x\nx\nz\n')
		bad = self.run_subst(block('three', '3', self.a) + block('missing', 'q', self.b))
		self.assertNotEqual(bad.returncode, 0)
		self.assertIn('nothing written', bad.stderr)
		self.assertEqual(self.read(self.a), '1\n\ttwo\nthree\n')

	def test_path_line_stays_for_later_blocks(self):
		r = self.run_subst(block('one', '1', self.a) + block('three', '3') + block('y', 'z', self.b))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), '1\n\ttwo\n3\n')
		self.assertEqual(self.read(self.b), 'x\nx\nz\n')
		self.assertIn('No such file', self.run_subst(block('1', 'one', self.a) + block('3', 'three', 'nope')).stderr)

	def test_range(self):
		with open(self.a, 'w') as f:
			f.write('def f():\n\ta = 1\n\t...\n\treturn a\n\ndef g():\n\treturn 2\n')
		r = self.run_subst(block('def f():\n...\n\treturn a', 'def f():\n\treturn 1'), self.a)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), 'def f():\n\treturn 1\n\ndef g():\n\treturn 2\n')
		# An indented "..." is code, a start found twice or a missing end writes nothing.
		self.assertIn('not found', self.run_subst(block('def g():\n\t...\n\treturn 2', 'x'), self.a).stderr)
		self.assertIn('range start found 2 times', self.run_subst(block('def \n...\n\treturn 2', 'x'), self.a).stderr)
		self.assertIn('range end not found', self.run_subst(block('def g():\n...\nnope', 'x'), self.a).stderr)
		self.assertEqual(self.read(self.a), 'def f():\n\treturn 1\n\ndef g():\n\treturn 2\n')

	def test_ambiguous_and_all(self):
		r = self.run_subst(block('x', 'w'), self.b)
		self.assertIn('found 2 times', r.stderr)
		r = self.run_subst(block('x', 'w'), '-a', self.b)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.b), 'w\nw\ny\n')

	def test_indentation_is_adapted(self):
		# Spaces for the file's tab: REPLACE gets tabs too.
		r = self.run_subst(block('    two', '    2\n        2b'), self.a)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertIn('spaces made tabs', r.stdout)
		self.assertEqual(self.read(self.a), 'one\n\t2\n\t\t2b\nthree\n')
		# A common indent left out of the block.
		with open(self.b, 'w') as f:
			f.write('def f():\n    if x:\n        go()\n')
		r = self.run_subst(block('if x:\n    go()', 'if y:\n    go()\n    stop()'), self.b)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.b), 'def f():\n    if y:\n        go()\n        stop()\n')

	def test_whitespace_hint(self):
		# Two places match once indentation is ignored: nothing is guessed.
		with open(self.b, 'w') as f:
			f.write('\tx\n  x\n')
		r = self.run_subst(block('    x', 'y'), self.b)
		self.assertIn('whitespace is ignored', r.stderr)

	def test_backup_and_path_inside_block(self):
		bak = os.path.join(self.d, 'bak')
		self.assertEqual(self.run_subst(block('one', '1'), '-b', bak, self.a).returncode, 0)
		self.assertEqual(self.run_subst(block('1', 'uno'), '-b', bak, self.a).returncode, 0)
		with open(os.path.join(bak, 'a.txt')) as f:
			self.assertEqual(f.read(), 'one\n\ttwo\nthree\n')
		with open(os.path.join(bak, 'a.txt.1')) as f:
			self.assertEqual(f.read(), '1\n\ttwo\nthree\n')
		r = self.run_subst(f'<<<<<<< SEARCH\n{self.a}\nuno\n=======\nx\n>>>>>>> REPLACE\n')
		self.assertIn('is inside the block', r.stderr)

	def test_crlf_and_mode_and_symlink(self):
		with open(self.a, 'w', newline='') as f:
			f.write('p\r\nq\r\n')
		os.chmod(self.a, 0o755)
		link = os.path.join(self.d, 'link')
		os.symlink(self.a, link)
		r = self.run_subst(block('p\nq', 'r\ns'), link)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertTrue(os.path.islink(link))
		self.assertEqual(self.read(self.a), 'r\r\ns\r\n')
		self.assertEqual(os.stat(self.a).st_mode & 0o777, 0o755)

	def test_part_of_a_line(self):
		r = self.run_subst(block('hre', 'HRE'), self.a)
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), 'one\n\ttwo\ntHREe\n')

	def test_dry_run(self):
		r = self.run_subst(block('one', '1'), '-n', self.a)
		self.assertIn('+1', r.stdout)
		self.assertEqual(self.read(self.a), 'one\n\ttwo\nthree\n')

	def test_stray_line_with_default_file(self):
		r = self.run_subst('fix the first word\n' + block('one', '1'), self.a)
		self.assertEqual(r.returncode, 0, r.stderr)

	def test_two_spellings_are_one_file(self):
		link = os.path.join(self.d, 'link.txt')
		os.symlink(self.a, link)
		r = self.run_subst(block('one', 'ONE', self.a) + block('three', 'THREE', link))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), 'ONE\n\ttwo\nTHREE\n')
		self.assertTrue(os.path.islink(link))

	@unittest.skipIf(os.geteuid() == 0, 'root writes into any folder')
	def test_a_failed_write_changes_no_file(self):
		shut = os.path.join(self.d, 'shut')
		os.mkdir(shut)
		c = os.path.join(shut, 'c.txt')
		with open(c, 'w') as f:
			f.write('c\n')
		os.chmod(shut, 0o555)
		self.addCleanup(os.chmod, shut, 0o755)
		r = self.run_subst(block('one', 'ONE', self.a) + block('c', 'C', c))
		self.assertEqual(r.returncode, 1)
		self.assertIn('nothing written', r.stderr)
		self.assertEqual(self.read(self.a), 'one\n\ttwo\nthree\n')
		self.assertEqual([n for n in os.listdir(self.d) if n.startswith('.subst-')], [])

	def test_separator_line_inside_search_is_refused(self):
		text = 'Title\n=======\nbody\n'
		with open(self.a, 'w') as f:
			f.write(text)
		r = self.run_subst(block('Title\n=======\nbody', 'New', self.a))
		self.assertEqual(r.returncode, 1, r.stdout)
		self.assertIn('=======', r.stderr)
		self.assertEqual(self.read(self.a), text)
		# In REPLACE alone it is plain text.
		r = self.run_subst(block('body', 'Next\n=======\nbody', self.a))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), 'Title\n=======\nNext\n=======\nbody\n')

	def test_adapted_block_keeps_a_blank_line_at_its_end(self):
		with open(self.a, 'w') as f:
			f.write('\tif x:\n\t\ta()\n\tb()\n')
		r = self.run_subst(block('    if x:\n        a()', '    if x:\n        a()\n', self.a))
		self.assertEqual(r.returncode, 0, r.stderr)
		self.assertEqual(self.read(self.a), '\tif x:\n\t\ta()\n\n\tb()\n')

	def test_markdown_keeps_the_mdfmt_layout(self):
		path = os.path.join(self.d, 'table.md')
		for text, want in (
			('| a | b |\n|---|---|\n| 1 | 2 |\n', '| a      | b |\n|--------|---|\n| longer | 2 |\n'),
			('| a|b |\n|-|-|\n| 1 |2 |\n', '| a|b |\n|-|-|\n| longer |2 |\n'),
		):
			with open(path, 'w') as f:
				f.write(text)
			r = self.run_subst(block('| 1 |', '| longer |'), path)
			self.assertEqual(r.returncode, 0, r.stderr)
			self.assertEqual(self.read(path), want)

	def test_help_shows_the_block_format(self):
		self.assertIn('<<<<<<< SEARCH', self.run_subst('', '-h').stdout)


if __name__ == '__main__':
	unittest.main()
