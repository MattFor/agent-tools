import os
import subprocess
import sys
import tempfile
import unittest

BIN = os.path.join(os.path.dirname(__file__), '..', 'bin', 'seek')
FILES = {
	'a.py': 'import os\n\nLIMIT = 3\n\n\nclass Cart:\n\tdef total(\n\t\tself,\n\t):\n\t\treturn LIMIT\n\n\tdef clear(self):\n\t\tself.x = 1\n',
	'use.py': 'from a import Cart\n\n\ndef checkout():\n\tcart = Cart()\n\treturn cart.total()\n',
	'b.rs': 'impl Node {\n    pub async fn send_all(&self) -> u8 {\n        if x {\n            self.go();\n        }\n    }\n}\n\nfn after() {}\n',
	'c.c': '#include <a.h>\nint proto(int a);\nstatic int\nother;\nint run_it(int a)\n{\n#ifdef X\n\tstep(a);\n#endif\n\treturn a;\n}\nint z;\n',
	'd.ts': 'export const load = async (a: string) => {\n  await fetchIt(a);\n};\n\nclass A {\n  save(x: number): void {\n    if (x) {\n      write(x);\n    }\n  }\n}\n',
	'e.sh': 'go() {\n  echo deploy\n}\ngo\n',
	'f.md': '# Top\n\nintro\n\n## Setup\n\n```sh\n# not a heading\n```\n\ninstall it\n\n## Next\n\nmore\n',
	'g.toml': '[one]\na = 1\n\n[two]\nb = 2\n',
	'.hidden/h.txt': 'only_here\n',
	'long.py': 'def long():\n' + ''.join(f'\tstep_{i} = {i}\n' for i in range(300)) + '\treturn needle\n',
}


class Seek(unittest.TestCase):
	def setUp(self):
		tmp = tempfile.TemporaryDirectory()
		self.addCleanup(tmp.cleanup)
		self.dir = tmp.name
		for name, text in FILES.items():
			path = os.path.join(self.dir, name)
			os.makedirs(os.path.dirname(path), exist_ok=True)
			with open(path, 'w', encoding='utf-8') as f:
				f.write(text)

	def seek(self, *args, code=0):
		r = subprocess.run([sys.executable, BIN, *args], check=False, capture_output=True, text=True, cwd=self.dir)
		self.assertEqual(r.returncode, code, r.stdout + r.stderr)
		return r.stdout + r.stderr

	def test_outline_ranges(self):
		def outline(name):
			return [' '.join(x.split()[:1]) for x in self.seek('-o', name).splitlines()[1:]]

		self.assertEqual(outline('a.py'), ['6-13', '7-10', '12-13'])
		self.assertEqual(outline('b.rs'), ['1-7', '2-6', '9-9'])
		self.assertEqual(outline('c.c'), ['5-11'])
		self.assertEqual(outline('d.ts'), ['1-3', '5-11', '6-10'])
		self.assertEqual(outline('e.sh'), ['1-3'])
		self.assertEqual(outline('f.md'), ['1-15', '5-12', '13-15'])
		self.assertEqual(outline('g.toml'), ['1-3', '4-5'])

	def test_match_is_shown_in_its_block(self):
		self.assertEqual(
			self.seek('fetchIt', 'd.ts').splitlines(),
			['== d.ts', '   1  export const load = async (a: string) => {', '   2:   await fetchIt(a);', '   3  };'],
		)

	def test_definition_comes_first_and_alone_with_d(self):
		self.assertTrue(self.seek('Cart').startswith('== a.py\n   6: class Cart:'))
		self.assertNotIn('use.py', self.seek('-d', 'Cart'))
		self.assertIn('no definition found', self.seek('-d', 'LIMIT', code=1))

	def test_long_block_is_cut_to_its_head_and_the_match(self):
		out = self.seek('needle')
		self.assertIn('   1  def long():\n   …\n', out)
		self.assertIn(' 302:     return needle', out)
		self.assertNotIn('step_100', out)

	def test_looser_searches_are_announced(self):
		self.assertIn("'SendAll': no exact match", self.seek('SendAll'))
		self.assertNotIn('no exact match', self.seek('-i', 'FETCHIT'))
		self.assertIn('only in hidden or ignored files', self.seek('only_here'))
		self.assertIn('searched as plain text', self.seek('proto('))
		self.assertIn("'nowhere': no match", self.seek('nowhere', code=1))
		self.assertIn("'nowhere': no match", self.seek('LIMIT', 'nowhere'))

	def test_budget_lists_what_it_left_out(self):
		out = self.seek(r'\w', '-c', '300')
		self.assertIn('left out (', out)
		self.assertIn('long.py:', out)
		self.assertLess(len(out), 1500)

	def test_paths_and_globs(self):
		self.assertNotIn('a.py', self.seek('Cart', 'use.py'))
		self.assertNotIn('a.py', self.seek('Cart', '-g', 'use*'))
		self.assertIn('no such file: src/none.py', self.seek('Cart', 'src/none.py', code=2))

	def test_control_characters_do_not_reach_the_terminal(self):
		with open(os.path.join(self.dir, 'x.log'), 'w', encoding='utf-8') as f:
			f.write('evil \x1b[2J' + 'y' * 5000 + '\n')
		out = self.seek('evil')
		self.assertNotIn('\x1b', out)
		self.assertLess(len(out), 400)


if __name__ == '__main__':
	unittest.main()
