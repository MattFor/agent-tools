import os
import subprocess
import sys
import tempfile
import time
import unittest

BIN = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bin', 'seek'))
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


# File name, text, and what the outline lists.
LANGUAGES = [
	(
		's.swift',
		'class A {\n    deinit {\n    }\n    func `if`() {\n    }\n    @objc func b() {\n    }\n}\n',
		['1-8 class A {', '2-3 deinit {', '4-5 func `if`() {', '6-7 @objc func b() {'],
	),
	(
		's.vim',
		'function! s:Run()\n  echo 1\nendfunction\nfunction Go()\n  echo 1\nendfunction\n',
		['1-3 function! s:Run()', '4-6 function Go()'],
	),
	(
		's.rb',
		'class A\n  def ==(o)\n    true\n  end\n  def run\n    go\n  rescue E\n    no\n  end\nend\n',
		['1-10 class A', '2-4 def ==(o)', '5-9 def run'],
	),
	('s.pl', '=pod\n\nclass of things\n\n=cut\nsub a {\n}\n', ['6-7 sub a {']),
	('s.pyx', 'cdef int n\ncdef int add(int a):\n    return a\n', ['2-3 cdef int add(int a):']),
	(
		's.kt',
		'class A {\n    companion object {\n        val x = 1\n    }\n}\n',
		['1-5 class A {', '2-4 companion object {'],
	),
	(
		'e.kt',
		'class A {\n    fun missing(x: Int): List<Int> =\n        listOf(1).map {\n            it\n        }.toList()\n\n    fun next() {\n    }\n}\n',
		['1-9 class A {', '2-5 fun missing(x: Int): List<Int> =', '7-8 fun next() {'],
	),
	('s.go', 'package a\ntype (\n\tFoo struct {\n\t\tfn func()\n\t}\n)\n', ['3-5 Foo struct {']),
	('r.rs', 'fn run<\n    T: Copy,\n>(\n    x: T,\n) -> T {\n    x\n}\n', ['1-7 fn run<']),
	(
		's.ts',
		"import {\n  type Foo,\n} from 'x';\ninterface P {\n  name: (a: string) => void;\n}\n",
		['4-6 interface P {'],
	),
	(
		't.js',
		"const esc = (s) => s.replace(/\\(/g, '');\nconst two = (host) =>\n  new Promise((ok) => {\n    ok(host);\n  });\nconst x = 1;\nfoo(x)\nconst { a } = x\nfunction z() {\n}\n",
		["1-1 const esc = (s) => s.replace(/\\(/g, '');", '2-5 const two = (host) =>', '9-10 function z() {'],
	),
	(
		'n.cpp',
		'namespace a {\nvoid f(int x,\n       int y) {\n}\nvoid g() {\n}\n}\n',
		['1-7 namespace a {', '2-4 void f(int x,', '5-6 void g() {'],
	),
	(
		'e.h',
		'typedef struct\n  {\n    int quot;\n  } div_t;\nenum k { A,\n         B };\nint z(void) { }\n',
		['1-4 typedef struct … } div_t', '5-6 enum k { A,', '7-7 int z(void) { }'],
	),
	(
		'o.m',
		'@implementation A\n- (void)run {\n\tgo();\n}\n- (int)add:(int)a\n{\n\treturn a;\n}\n@end\n',
		['1-9 @implementation A', '2-4 - (void)run {', '5-8 - (int)add:(int)a'],
	),
	('tick.js', 'const a = `x\nfunction no() {\n`;\nfunction yes() {\n}\n', ['4-5 function yes() {']),
	('lone.js', '// it\nx = /`/;\ny = "a"; z = `;\nfunction yes() {\n}\n', ['4-5 function yes() {']),
	('glob.php', '<?php\n$a = 1; /* one\nfunction no() {\n*/\nfunction yes() {\n}\n', ['5-6 function yes() {']),
	('X.java', 'class X\n\textends Y {\n\tint a() {\n\t}\n}\n', ['1-5 class X', '3-4 int a() {']),
	(
		'i.rs',
		'impl<T: Copy> Show for Cart<T>\nwhere\n\tT: Copy,\n{\n\tfn a() {}\n}\n',
		['1-6 impl<T: Copy> Show for Cart<T>', '5-5 fn a() {}'],
	),
	('c.c', '/* Adds. */\nstatic int\nadd(int a)\n{\n}\n', ['3-5 add(int a) -- Adds.']),
]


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

	def names(self, name, text):
		"""`first-last name` of each block that the outline of this file lists."""
		with open(os.path.join(self.dir, name), 'w', encoding='utf-8', newline='') as f:
			f.write(text)
		out = [x.split(None, 1) for x in self.seek('-o', name).splitlines()[1:]]
		return [f'{x} {y.split("  -- ")[0].strip()}' for x, y in out]

	def test_cpp_outline(self):
		text = """namespace app
{

class Socket final : public Base
{
public:
	explicit Socket( int fd ) : // owns it
		fd_( fd ),
		open_( true )
	{
	}
	void setCount( int n ) { count = n; };
	[[nodiscard]] std::span<const Value> items() const noexcept override
	{
		return fn( user, &record );
	}
	int declared( int x );
private:
	int fd_;
};

std::map<int, std::string> Socket::read(
	int a,
	int b = 3 )
{
	if ( a < b )
	{
		install( a );
	}
	Q_ASSERT( a );
	return {};
}

}
struct Later;
typedef struct
{
	int x;
} Point;
static struct option longopts[] = {
	{ "a", 1 },
};
bool operator==( const Point& a, const Point& b )
{
	return true;
}
"""
		self.assertEqual(
			self.names('x.cpp', text),
			[
				'1-34 namespace app',
				'4-20 class Socket final : public Base',
				'7-11 explicit Socket( int fd ) : // owns it',
				'12-12 void setCount( int n ) { count = n; };',
				'13-16 [[nodiscard]] std::span<const Value> items() const noexcept override',
				'22-32 std::map<int, std::string> Socket::read(',
				'36-39 typedef struct … } Point',
				'43-46 bool operator==( const Point& a, const Point& b )',
			],
		)
		self.assertIn('  39: } Point;', self.seek('-d', 'Point', 'x.cpp'))

	def test_script_outline(self):
		text = """const find = (entry, now = Date.now()) =>
  entry + now;
export const menu = {
  label: translate('x'),
  pick: () => {
    go();
  },
};
class Db {
  blank()
  {
  }
  set({
    a,
  }) {
    if (a) {
    }
  }
  async *delete(id) {
  }
}
await load('x');
handlers[name] = function (a) {
};
function open(o: {
  a: number;
}): void {
}
type Open = (
  back: (data: string) => void
) => void
describe('the menu', () => {
  it('opens', () => {
  });
});
"""
		self.assertEqual(
			[x.split()[0] + ' ' + ' '.join(x.split()[1:3]) for x in self.names('x.ts', text)],
			[
				'1-2 const find',
				'5-7 pick: ()',
				'9-21 class Db',
				'10-12 blank()',
				'13-18 set({',
				'19-20 async *delete(id)',
				'23-24 handlers[name] =',
				'25-28 function open(o:',
				'29-31 type Open',
				"32-35 describe('the menu',",
				"33-34 it('opens', ()",
			],
		)

	def test_other_languages(self):
		def starts(name, text):
			return [x.split()[0] for x in self.names(name, text)]

		self.assertEqual(
			starts(
				'x.rs',
				'fn f(k: K) -> u8 {\n\tmatch k {\n\t\tK::A => (1),\n\t\tK::B(x) => { 2 }\n\t\tbusy: Some(1),\n\t}\n}\n',
			),
			['1-7'],
		)
		self.assertEqual(
			starts(
				'X.java',
				'class X {\n\t@Get("/a") public <T> List<T> of(int a) throws E {\n\t\ttry (In i = open()) {\n\t\t}\n\t}\n'
				'\tint delete(int a) {\n\t}\n\tnative void none();\n}\n',
			),
			['1-9', '2-5', '6-7'],
		)
		self.assertEqual(
			starts('x.cs', 'class X\n{\n\tstatic int F(int a) => a;\n\tvoid G()\n\t{\n\t}\n}\n'), ['1-7', '3-3', '4-6']
		)
		self.assertEqual(
			starts('x.go', 'func (r *T) Name(a int) error {\n\treturn nil\n}\ntype T struct {\n}\n'), ['1-3', '4-5']
		)
		self.assertEqual(
			starts('x.lua', 'function a.b(x)\n\tlocal t = {\n\t}\nend\nt[k] = function()\nend\n'), ['1-4', '5-6']
		)
		self.assertEqual(starts('x.rb', 'class A\n  def b(x)\n    y\n  end\nend\n'), ['1-5', '2-4'])
		self.assertEqual(starts('x.sh', 'a() {\n\ttest -f x\n}\nfunction b\n{\n\ttype c\n}\n'), ['1-3', '4-7'])
		self.assertEqual(
			starts('tool', '#!/usr/bin/env python3\n@wraps(x)\ndef f(\n\ta,\n):\n\t"""def g(): no"""\n'), ['3-6']
		)
		self.assertEqual(starts('old.py', 'def f():\n\tprint "x"\n'), ['1-2'])
		self.assertEqual(self.seek('-o', 'g.toml', '.hidden/h.txt').count('=='), 1)

	def test_what_each_language_calls_a_definition(self):
		for name, text, expected in LANGUAGES:
			with self.subTest(name):
				self.write(f'lang/{name}', text)
				lines = self.seek('-o', f'lang/{name}').splitlines()[1:]
				self.assertEqual([' '.join(x.split()) for x in lines], expected)

	def test_a_file_that_is_not_plain_utf8(self):
		with open(os.path.join(self.dir, 'cr.txt'), 'wb') as f:
			f.write(b'10%\r20%\r30%\nneedle_cr\r\n')
		self.assertIn('   2: needle_cr\n', self.seek('needle_cr'))
		with open(os.path.join(self.dir, 'wide.ts'), 'wb') as f:
			f.write('class Wide {\n}\n'.encode('utf-16'))
		self.assertIn('1-2    class Wide', self.seek('-o', 'wide.ts'))
		with open(os.path.join(self.dir, 'raw.bin'), 'wb') as f:
			f.write(b'class X {\0\n}\n')
		self.assertNotIn('class X', self.seek('-o', 'raw.bin'))
		with open(os.path.join(self.dir, 'plain.toml'), 'w', encoding='utf-8') as f:
			f.write('key = "no_table"\n')
		self.assertIn('no_table', self.seek('no_table', 'plain.toml'))

	def test_the_outline_says_what_a_block_does(self):
		text = """// ---- helpers ----

// Opens the file. A second sentence.
template <typename T>
void load( T x )
{
}
/**
 * @brief Closes it
 * after use.
 */
void close()
{
}
// NOLINTNEXTLINE
void none()
{
}
"""
		with open(os.path.join(self.dir, 'x.cpp'), 'w', encoding='utf-8') as f:
			f.write(text)
		out = [x.partition('  -- ')[2] for x in self.seek('-o', 'x.cpp').splitlines()[1:]]
		self.assertEqual(out, ['Opens the file.', 'Closes it after use.', ''])
		with open(os.path.join(self.dir, 'x.py'), 'w', encoding='utf-8') as f:
			f.write(
				'class A:\n\t"""One\n\tthing.\n\n\tMore."""\n\n\t# Not a docstring\n\t@property\n\tdef b(self):\n\t\tpass\n'
			)
		out = [x.partition('  -- ')[2] for x in self.seek('-o', 'x.py').splitlines()[1:]]
		self.assertEqual(out, ['One thing.', 'Not a docstring'])

	def test_a_long_outline_gives_way_to_names_and_then_to_folders(self):
		for d in ('src', 'src/gui', 'src/net'):
			os.makedirs(os.path.join(self.dir, d), exist_ok=True)
			for n in range(3):
				with open(os.path.join(self.dir, d, f'm{n}.py'), 'w', encoding='utf-8') as f:
					f.write(''.join(f'def job_{n}_{i}():\n\t"""Does the job {i}."""\n\n\n' for i in range(20)))
		full = self.seek('-o', 'src', '-c', '99999')
		self.assertIn('  -- Does the job 3.', full)
		self.assertLess(full.index('src/m2.py'), full.index('src/gui/m0.py'))
		self.assertNotIn('--', self.seek('-o', 'src', '-c', str(len(full) - 100)).split('\n', 1)[1])
		short = self.seek('-o', 'src', '-c', '2500')
		self.assertIn('== src/gui/m0.py (80 lines): job_0_0, job_0_1', short)
		self.assertIn(f'! only the names: use -c {len(full)} or a smaller folder to see', short)
		self.assertNotIn('!', self.seek('-o', 'src', '-c', str(len(full))))
		small = self.seek('-o', 'src', '-c', '900')
		self.assertIn('== src/gui/ (3 files, 60 definitions)', small)
		self.assertIn('== src/m0.py (80 lines): job_0_0', small)
		tree = self.seek('--depth', '1', 'src', '-c', '99999')
		self.assertIn('== src/net/ (3 files, 60 definitions)', tree)
		self.assertIn('   1-2    def job_2_0():', tree)
		self.assertEqual(self.seek('--depth', '0', 'src'), '== src/ (9 files, 180 definitions)\n')
		self.assertIn('--depth needs 0 or more', self.seek('--depth', '-1', 'src', code=2))

	def write(self, name, text):
		path = os.path.join(self.dir, name)
		os.makedirs(os.path.dirname(path), exist_ok=True)
		with open(path, 'wb') as f:
			f.write(text.encode() if isinstance(text, str) else text)

	def test_a_definition_is_found_behind_many_files_with_calls(self):
		for n in range(205):
			self.write(f'many/{n:03}.py', 'save(1)\n')
		self.write('many/z.py', 'def save(x):\n\treturn x\n')
		self.assertIn('== many/z.py\n   1: def save(x):', self.seek('-d', 'save', 'many'))
		self.assertRegex(self.seek('save', 'many'), r'^! 6 more files .* were not read.*\n== many/z.py\n')
		self.write('many/z.js', 'const store = async (a, b = 1) =>\n  a;\n')
		for n in range(205):
			self.write(f'many/{n:03}.js', 'store(1);\n')
		self.assertIn('many/z.js', self.seek('-d', 'store', 'many'))

	def test_what_d_takes_as_a_name(self):
		self.assertIn('   6: class Cart:', self.seek('-d', 'class Cart'))
		self.assertIn('   7:     def total(', self.seek('-d', 'def total'))
		self.write('n.rs', 'impl<T> Display for Bar<T> {\n\tfn fmt(&self) {\n\t}\n}\n')
		self.assertIn('   1: impl<T> Display for Bar<T> {', self.seek('-d', 'Bar', 'n.rs'))
		self.write('n.cs', 'class A\n{\n\tpublic object Convert(object v)\n\t{\n\t}\n}\n')
		self.assertIn('   3:     public object Convert', self.seek('-d', 'Convert', 'n.cs'))

	def test_braces_in_comments_and_characters(self):
		text = (
			"int f( char c = '{' ) // {\n{\n/* { */\n\treturn 1; /* end */\n}\n"
			'/*/////\nint hidden()\n{\n}\n/////*/\nint g()\n{\n\tif ( a )\n\t{\n/* x\n\t*/ }\n/* end */ }\nint h()\n{\n}\n'
		)
		self.assertEqual([x.split()[0] for x in self.names('x.c', text)], ['1-5', '11-17', '18-20'])

	def test_a_match_after_a_nested_block_belongs_to_the_outer_one(self):
		self.write('n.py', 'def outer():\n\tdef inner():\n\t\treturn 1\n\n\treturn target\n')
		self.assertTrue(self.seek('target', 'n.py').startswith('== n.py\n   1  def outer():'))

	def test_hostile_input_takes_no_time(self):
		text = 'int f(int a) ' + '&' * 200 + '\n' + 'x' + ' \\"a' * 20000 + '\nint g()\n{\n}\n'
		self.write('ifdef.c', '#ifdef A\nint f(int a) {\n#else\nint f() {\n#endif\n\treturn 1;\n}\n' * 1500)
		self.write('line.txt', 'a' * 5000 + '!\n')
		self.write('open.c', 'struct a {\n' * 4000)
		self.write('flat.c', 'int f()\n{\n}\n' * 5000 + 'x = needle;\n' * 20000)
		start = time.monotonic()
		self.assertEqual(self.names('amp.cpp', text), ['3-5 int g()'])
		self.assertIn('ifdef.c', self.seek('-o', 'ifdef.c', '-c', '500'))
		self.assertIn('line.txt', self.seek('(a+)+!', 'line.txt'))
		self.assertIn('open.c', self.seek('-o', 'open.c', '-c', '500'))
		self.assertIn('flat.c', self.seek('needle', 'flat.c', '-c', '500'))
		self.assertLess(time.monotonic() - start, 15)

	def test_odd_files_and_names(self):
		self.assertEqual(self.seek('Cart', 'a.py', '.').count('== a.py'), 1)
		self.assertEqual(self.seek('-o', 'a.py', '.').count('== a.py'), 1)
		self.assertEqual(self.seek('-o', '--depth', '0', '.').count('=='), 1)
		self.assertIn('not a file or folder', self.seek('x', '/dev/zero', code=2))
		self.write('none/a.txt', 'a\n')
		self.write('none/b.txt', 'b\n')
		self.assertIn('2 files without definitions', self.seek('-o', 'none', code=1))
		self.assertRegex(self.seek('-o', 'none', '-g', '[', code=2), '^! rg: .*\\[')
		self.write('doc.py', 'def one():\n\t"""a\rb"""\n\n\ndef two():\n\tpass\n')
		self.assertIn('   5: def two():', self.seek('-d', 'two', 'doc.py'))
		os.symlink('many', os.path.join(self.dir, 'link'))
		os.makedirs(os.path.join(self.dir, 'many/deep'))
		self.write('many/up.py', 'def upward():\n\tpass\n')
		os.symlink('many/deep', os.path.join(self.dir, 'down'))
		self.assertIn('def upward', self.seek('-d', 'upward', 'down/../up.py'))

	def test_each_line_is_printed_once_and_marked_when_it_matches(self):
		self.write(
			'n.py', 'class A:\n\tsize = 0\n\n\tdef grow(self):\n\t\tself.size += 1\n\n\tdef other(self):\n\t\tpass\n'
		)
		self.assertEqual(
			self.seek('size', 'n.py').splitlines()[1:],
			[
				'   1  class A:',
				'   2:     size = 0',
				'   3',
				'   4      def grow(self):',
				'   5:         self.size += 1',
				'   6',
				'   7      def other(self):',
				'   8          pass',
			],
		)
		self.write('log.txt', ''.join(f'row {i}\n' for i in range(1, 91)))
		numbers = [int(x[:4]) for x in self.seek('row', 'log.txt').splitlines()[1:]]
		self.assertEqual(numbers, list(range(1, 91)))

	def test_d_prints_a_long_function_whole_or_says_that_it_does_not(self):
		out = self.seek('-d', 'long')
		self.assertIn(' 302      return needle', out)
		self.assertNotIn('…', out)
		out = self.seek('-d', 'long', '-c', '1000')
		self.assertRegex(out, r'^! long.py:1-302 is cut off: -c (\d+) shows it, -o lists its parts\n== long.py\n')
		size = out.split('-c ')[1].split()[0]
		self.assertNotIn('cut off', self.seek('-d', 'long', '-c', size))

	def test_names_that_are_not_words(self):
		self.write('n.hpp', 'struct node {\n\tint a;\n};\ntypedef struct node2 {\n\tint b;\n} node2_t;\nclass A\n{\n\t~A()\n\t{\n\t}\n'
			'\tbool operator==( const A& b )\n\t{\n\t}\n};\n')  # fmt: skip
		self.assertIn('   9:     ~A()', self.seek('-d', '~A', 'n.hpp'))
		self.assertIn('  12:     bool operator==', self.seek('-d', 'operator==', 'n.hpp'))
		self.assertIn('   4  typedef struct node2 {', self.seek('-d', 'node2_t', 'n.hpp'))
		self.assertIn('typedef struct node2 { … } node2_t', self.seek('-o', 'n.hpp'))
		self.write('n.rb', 'def save!(x)\n  x\nend\n')
		self.assertIn('   1: def save!', self.seek('-d', 'save!', 'n.rb'))

	def test_ignored_files_are_announced_with_a_glob_too(self):
		self.write('.ignore', 'gen\n')
		self.write('gen/x.py', 'def made():\n\tpass\n')
		self.assertIn('only in hidden or ignored files', self.seek('made', '-g', '*.py'))
		self.assertNotIn('gen/', self.seek('-o', '-g', '*.py'))

	def test_errors_exit_with_2(self):
		self.assertIn("'x\\ny': rg:", self.seek('x\ny', code=2))
		self.assertIn('give a TERM', self.seek('', code=2))
		self.write('shut/a.py', 'save_it = 1\n')
		self.write('shut/b.py', 'x = 1\n')
		os.chmod(os.path.join(self.dir, 'shut/b.py'), 0)
		self.assertIn('   1: save_it', self.seek('saveIt', 'shut'))
		r = subprocess.run(
			[sys.executable, BIN, 'x'], check=False, capture_output=True, text=True, env={'PATH': '/none'}
		)
		self.assertEqual((r.returncode, r.stderr), (2, 'seek: needs ripgrep (rg)\n'))

	def test_carriage_returns_do_not_hide_the_end_of_a_line(self):
		self.write('w.txt', 'one:\r\ntwo\r\n')
		self.assertIn('   1: one:\n', self.seek('one:$', 'w.txt'))

	def test_a_name_that_is_not_utf8_and_a_closed_pipe(self):
		with open(os.path.join(os.fsencode(self.dir), b'n\xff.py'), 'w', encoding='utf-8') as f:
			f.write('raw_name = 1\n')
		self.assertIn('raw_name', self.seek('raw_name'))
		r = subprocess.run(
			f'"{sys.executable}" "{BIN}" step long.py | true; exit ${{PIPESTATUS[0]}}',
			shell=True,
			executable='/bin/bash',
			check=False,
			capture_output=True,
			text=True,
			cwd=self.dir,
		)
		self.assertEqual((r.returncode, r.stderr), (0, ''))

	def test_match_is_shown_in_its_block(self):
		self.assertEqual(
			self.seek('fetchIt', 'd.ts').splitlines(),
			['== d.ts', '   1  export const load = async (a: string) => {', '   2:   await fetchIt(a);', '   3  };'],
		)

	def test_definition_comes_first_and_alone_with_d(self):
		self.assertTrue(self.seek('Cart').startswith('== a.py\n   6: class Cart:'))
		self.assertNotIn('use.py', self.seek('-d', 'Cart'))
		self.assertIn('no definition found', self.seek('-d', 'LIMIT', code=1))
		self.assertIn('no definition found', self.seek('-d', 'x', 'd.ts', code=1))
		self.assertIn('no exact match', self.seek('-d', 'SendAll'))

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

	def test_one_large_block_stays_in_the_budget(self):
		out = self.seek('step', 'long.py', '-c', '2000')
		self.assertLess(len(out), 2400)
		self.assertIn('left out (', out)
		self.assertIn('   1  def long():', out)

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
