"""mutate-batch.py: real unittest and pytest runs, and output recorded from Jest, Vitest and pytest.

From the repository root: python3 -m unittest discover -s tests
"""
import importlib.util
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

TOOL = pathlib.Path(__file__).resolve().parent.parent / 'template/docs/reviews/tools/mutate-batch.py'
RULE = 'LIMIT = 5\n\n\ndef allowed(n):\n    return n <= LIMIT\n\n\ndef unguarded(n):\n    return n > 1000\n'
UNITTEST = '''import unittest
import rule


class T(unittest.TestCase):
    def test_limit(self):
        self.assertTrue(rule.allowed(5))
        self.assertFalse(rule.allowed(6))
'''
PYTEST = 'import rule\n\n\ndef test_limit():\n    assert rule.allowed(5)\n    assert not rule.allowed(6)\n'

# What the runners print when a file under test does not load: jest 30.5, vitest 3.2 and 5.1, pytest 9.1.
DID_NOT_LOAD = {
    'jest': 'FAIL t/rule.test.js\n  ● Test suite failed to run\n\n    Jest encountered an unexpected token\n',
    'jest, required inside a test': '''FAIL t/rule.test.js
  ● limit

    Jest encountered an unexpected token

    Jest failed to parse a file. This happens e.g. when your code or its dependencies use non-standard JavaScript syntax
''',
    'jest, required inside a test, the end only': '    Details:\n\n    SyntaxError: /project/src/rule.js: Unexpected token (1:22)\n',
    'ts-jest, required inside a test': '  ● limit\n\n    \x1b[96msrc/rule.ts\x1b[0m:\x1b[93m1\x1b[0m:\x1b[93m23\x1b[0m - \x1b[91merror\x1b[0m\x1b[90m TS1109: \x1b[0mExpression expected.\n',
    'jest with SWC, required inside a test': '  ● limit\n\n      x Expression expected\n       ,-[/project/src/rule.ts:3:1]\n\n    Caused by:\n        Syntax Error\n',
    'vitest': '⎯⎯⎯⎯⎯⎯ Failed Suites 1 ⎯⎯⎯⎯⎯⎯⎯\n\n FAIL  t/rule.test.js [ t/rule.test.js ]\nError: boom\n ❯ src/rule.js:1:7\n',
    'vitest 3, imported inside a test': ' FAIL  t/rule.test.js > limit\nRollupError: Parse failure: Expression expected\nAt file: /src/rule.js:1:17\n',
    'vitest 5, imported inside a test': ' FAIL  t/rule.test.js > limit\nRolldownError: Parse failure: Parse failed with 1 error:\nUnexpected token\n',
    'vitest 5, with its colours': '\x1b[31m\x1b[1mRolldownError\x1b[22m: Parse failure: Parse failed with 1 error:\nUnexpected token\x1b[39m\n',
    'vitest, not parsed, imported inside a test': ' FAIL  t/rule.test.js > limit\nError: Failed to parse source for import analysis because the content contains invalid JS syntax.\n',
    'vitest, TypeScript imported inside a test': ' FAIL  t/rule.test.js > limit\nError: Transform failed with 1 error:\n',
    'pytest, conftest.py': "ImportError while loading conftest '/project/tests/conftest.py'.\ntests/conftest.py:1: in <module>\n    import rule\n",
    'pytest, a test file': '_____________________ ERROR collecting tests/test_rule.py ______________________\ntests/test_rule.py:1: in <module>\n',
    'pytest, pytest_configure': 'INTERNALERROR> Traceback (most recent call last):\nINTERNALERROR> RuntimeError: boom\n',
}
# A test that failed, although the text looks close to one of the above.
FAILED = {
    'jest, JSON.parse threw': '''FAIL t/rule.test.js
  ● parse

    SyntaxError: Unexpected non-whitespace character after JSON at position 7 (line 1 column 8)
        at JSON.parse (<anonymous>)
''',
    'vitest': '⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯\n\n FAIL  t/rule.test.js > limit\nAssertionError: expected true to be false\n',
    'pytest': "E       SyntaxError: invalid syntax\nFAILED tests/test_rule.py::test_limit - SyntaxError: invalid syntax\n1 failed in 0.02s\n",
}
# The runner failed, but no test did: a missed coverage threshold, a config or a plugin that does not load.
NO_TEST_FAILED = {
    'jest': 'Jest: Coverage for branches (50%) does not meet "global" threshold (100%)\n\nTest Suites: 1 passed, 1 total\nTests:       2 passed, 2 total\n',
    'jest, globalSetup': 'Error: Jest: Got error running globalSetup - /project/setup.js, reason: missing is not defined\n',
    'vitest': '      Tests  1 passed (1)\nERROR: Coverage for branches (50%) does not meet global threshold (100%)\n',
    'pytest': 'ERROR: Coverage failure: total of 75 is less than fail-under=100\nFAIL Required test coverage of 100% not reached. Total coverage: 75.00%\n2 passed in 0.02s\n',
    'pytest, a file that does not load, with --tb=no': 'ERROR tests/test_rule.py - NameError: name \'missing\' is not defined\n1 error in 0.05s\n',
}
# Stands in for a runner: passes on the untouched file, else prints a recording and fails.
FAKE = '''
import os, pathlib, sys, time
with open('runs.log', 'a') as log:
    log.write(pathlib.Path('rule.js').read_text())
time.sleep(float(os.environ.get('FAKE_SLEEP', '0')))
if 'BROKEN' in pathlib.Path('rule.js').read_text():
    getattr(sys, os.environ.get('FAKE_STREAM', 'stderr')).write(pathlib.Path('recording.txt').read_text(encoding='utf-8'))
    sys.exit(1)
'''
# Runs the tool and sends it a signal at a moment that is hard to hit from outside.
UNLUCKY = '''
import os, pathlib, signal, subprocess, sys
moment, tool = sys.argv.pop(1), sys.argv.pop(1)
write_bytes, start, free, writes = pathlib.Path.write_bytes, subprocess.Popen.__init__, subprocess.Popen.__del__, []


def write(path, data):
    if path.name == 'rule.js' and b'BROKEN' not in data:
        writes.append(path)
        if moment == f'write {len(writes)}':   # the file is open, so it is empty
            path.open('wb').close()
            os.kill(os.getpid(), signal.SIGTERM)
    return write_bytes(path, data)


def started(run, *args, **options):
    start(run, *args, **options)
    if moment == 'started' and 'BROKEN' in pathlib.Path('rule.js').read_text():   # the script does not know the process yet
        pathlib.Path('child.pid').write_text(str(run.pid))
        os.kill(os.getpid(), signal.SIGTERM)


def freed(run):
    if moment == 'freed' and 'BROKEN' in pathlib.Path('rule.js').read_text():
        os.kill(os.getpid(), signal.SIGTERM)
    free(run)


pathlib.Path.write_bytes, subprocess.Popen.__init__, subprocess.Popen.__del__ = write, started, freed
exec(compile(open(tool, encoding='utf-8').read(), tool, 'exec'))
'''


class MutateBatch(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        (self.dir / 'rule.py').write_text(RULE)
        (self.dir / 'rule.js').write_text('const LIMIT = 5;\n')
        (self.dir / 'fake.py').write_text(FAKE)
        os.utime(self.dir / 'rule.py', (1000000000, 1000000000))

    def start(self, target, file, runner, **env):
        return subprocess.Popen(
            [sys.executable, str(TOOL), target, file], cwd=self.dir, text=True, encoding='utf-8',
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'MUTATE_TEST_CMD': f'"{sys.executable}" {runner}', **env},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )

    def left_running(self):
        """Whether the process of child.pid still runs a few seconds later; a zombie does not run."""
        pid = (self.dir / 'child.pid').read_text().strip()
        self.assertRegex(pid, '^[0-9]+$')
        end = time.time() + 5
        while True:
            state = subprocess.run(['ps', '-o', 'stat=', '-p', pid], stdout=subprocess.PIPE, text=True).stdout
            if not state.strip() or state.startswith('Z'):
                return False
            if time.time() > end:
                return True
            time.sleep(0.05)

    def check(self, target, file, mutations, runner='-m unittest', **env):
        """Returns the exit code, the verdicts in order, and everything that was printed."""
        run = self.start(target, file, runner, **env)
        out, _ = run.communicate('\n'.join(mutations) + '\n', timeout=60)
        return run.returncode, [line.split(' |')[0].strip() for line in out.split('counts:')[0].splitlines() if ' | ' in line], out

    def unchanged(self, name='rule.py', text=RULE):
        self.assertEqual((self.dir / name).read_text(), text)
        self.assertFalse((self.dir / f'{name}.mutate-orig').exists())

    def test_every_verdict_with_unittest(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST)
        for target in ('test_rule', 'discover'):   # a module that does not load is reported differently
            with self.subTest(target):
                code, verdicts, out = self.check(target, 'rule.py', [
                    'n <= LIMIT ==> n < LIMIT', 'n > 1000 ==> n > 1001', 'LIMIT = 5\\n ==> LIMIT = missing\\n', 'n >= LIMIT ==> n', 'n <= LIMIT',
                ])
                self.assertEqual((code, verdicts), (1, ['KILLED', 'SURVIVED', 'INVALID', 'NOT FOUND', 'BAD LINE']), out)
                self.unchanged()
        self.assertEqual(self.check('test_rule', 'rule.py', ['n <= LIMIT ==> n < LIMIT'])[0], 0)
        self.assertEqual(self.check('test_rule', 'rule.py', [])[0], 1, 'no mutation proves nothing')

    def test_nothing_is_mutated_when_the_tests_do_not_pass_or_do_not_exist(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST.replace('allowed(6)', 'allowed(5)'))
        (self.dir / 'empty').mkdir()
        for target, reason in {'test_rule': 'fail', 'discover -s empty': 'none', 'no_such_test': 'invalid'}.items():
            with self.subTest(target):
                code, verdicts, out = self.check(target, 'rule.py', ['n <= LIMIT ==> n < LIMIT'])
                self.assertEqual((code, verdicts), (1, []))
                self.assertIn(f'({reason}); nothing was mutated', out)
        self.unchanged()

    def test_python_that_does_not_compile_is_invalid_wherever_it_is_imported(self):
        (self.dir / 'test_rule.py').write_text(
            UNITTEST.replace('import rule\n', '').replace('        self.assertTrue', '        import rule\n        self.assertTrue'))
        for mark in (b'', b'\xef\xbb\xbf'):   # some editors on Windows put a byte order mark in front
            with self.subTest(mark):
                (self.dir / 'rule.py').write_bytes(mark + RULE.encode())
                code, verdicts, out = self.check('test_rule', 'rule.py', ['return n <= LIMIT ==> return n <=', 'n <= LIMIT ==> n < LIMIT'])
                self.assertEqual((code, verdicts), (1, ['INVALID', 'KILLED']), out)

    @unittest.skipUnless(importlib.util.find_spec('pytest'), 'pytest is not installed')
    def test_pytest_with_the_module_imported_by_conftest(self):
        (self.dir / 'test_rule.py').write_text(PYTEST)
        (self.dir / 'conftest.py').write_text('import rule  # noqa: F401\n')
        code, verdicts, out = self.check('test_rule.py', 'rule.py', [
            'n <= LIMIT ==> n < LIMIT', 'n > 1000 ==> n > 1001', 'LIMIT = 5\\n ==> LIMIT = missing\\n', 'return n <= LIMIT ==> return n <=',
        ], '-m pytest -q -p no:cacheprovider')
        self.assertEqual((code, verdicts), (1, ['KILLED', 'SURVIVED', 'INVALID', 'INVALID']), out)

    def test_recorded_output_of_other_runners(self):
        for expected, recordings in (('INVALID', DID_NOT_LOAD), ('KILLED', FAILED)):
            for name, text in recordings.items():
                with self.subTest(name):
                    (self.dir / 'recording.txt').write_text(text, encoding='utf-8')
                    for stream in ('stdout', 'stderr'):   # pytest writes to the first, Jest to the second, Vitest to both
                        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], 'fake.py', FAKE_STREAM=stream)
                        self.assertEqual(verdicts, [expected], out)

    def test_a_runner_that_failed_without_a_failed_test_proves_nothing(self):
        for name in ('jest', 'vitest', 'pytest', 'unittest'):   # known by the name in the command
            (self.dir / f'{name}.py').write_text(FAKE)
        for expected, recordings in (('INVALID', NO_TEST_FAILED), ('KILLED', {
            'jest': 'Tests:       1 failed, 1 passed, 2 total\n', 'vitest': '      Tests  \x1b[1m\x1b[31m1 failed\x1b[39m\x1b[22m (1)\n',
            'pytest': 'FAILED tests/test_rule.py::test_limit - assert False\n', 'pytest, a fixture': 'ERROR tests/test_rule.py::test_limit - boom\n',
            'unittest': 'Ran 1 test in 0.000s\n\nFAILED (failures=1)\n',
        })):
            for name, text in recordings.items():
                with self.subTest(name, expected=expected):
                    (self.dir / 'recording.txt').write_text(text, encoding='utf-8')
                    code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], f'{name.split(",")[0]}.py')
                    self.assertEqual(verdicts, [expected], out)

    def test_a_check_in_setUpModule_counts_as_a_test(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST + '\n\ndef setUpModule():\n    assert rule.unguarded(1001)\n')
        code, verdicts, out = self.check('test_rule', 'rule.py', ['n > 1000 ==> n > 1001'])
        self.assertEqual((code, verdicts), (0, ['KILLED']), out)

    def test_what_a_passing_run_prints_does_not_matter(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST.replace('def test_limit(self):', 'def test_limit(self):\n        print("ERROR collecting, No tests found")'))
        self.assertEqual(self.check('test_rule', 'rule.py', ['n > 1000 ==> n > 1001'])[1], ['SURVIVED'])

    def test_a_test_that_reads_stdin_does_not_eat_the_list(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST.replace(
            'def test_limit(self):', 'def test_limit(self):\n        import subprocess, sys\n        subprocess.run([sys.executable, "-c", "import sys; sys.stdin.read()"])'))
        self.assertEqual(self.check('test_rule', 'rule.py', ['n <= LIMIT ==> n < LIMIT'] * 2)[1], ['KILLED'] * 2)

    def test_the_marks_can_be_set_for_another_runner(self):
        (self.dir / 'recording.txt').write_text('could not load the crate [E0425]\n')
        self.assertEqual(self.check('', 'rule.js', ['5 ==> BROKEN'], 'fake.py')[1], ['KILLED'])
        self.assertEqual(self.check('', 'rule.js', ['5 ==> BROKEN'], 'fake.py', MUTATE_INVALID='crate [E0425]')[1], ['INVALID'], 'plain text, no pattern')
        self.assertEqual(self.check('', 'rule.js', ['5 ==> BROKEN'], 'fake.py', MUTATE_NO_TESTS='crate [E0425]')[1], ['NO TESTS'])

    def test_a_second_run_in_the_same_checkout_is_refused(self):
        (self.dir / '.git').mkdir()
        (self.dir / 'package').mkdir()
        (self.dir / 'package/rule.js').write_text('const LIMIT = 5;\n')
        (self.dir / 'recording.txt').write_text('a test failed\n')
        first = self.start('', 'rule.js', 'fake.py', FAKE_SLEEP='1')
        first.stdin.write('5 ==> BROKEN\n')
        first.stdin.close()
        end = time.time() + 30
        while not (self.dir / 'rule.js.mutate-orig').exists():
            self.assertLess(time.time(), end)
            time.sleep(0.02)
        for file in ('rule.js', 'rule.py'):
            code, verdicts, out = self.check('', file, ['5 ==> 6'], 'fake.py')
            self.assertEqual((code, verdicts), (1, []))
            self.assertIn('another mutation check is running', out)
            self.assertNotIn('delete it', out, 'that backup belongs to the run at work')
        run = subprocess.run([sys.executable, str(TOOL), '', 'rule.js'], cwd=self.dir / 'package', input='', capture_output=True, text=True)
        self.assertIn('another mutation check is running', run.stderr, 'another package, the same checkout')
        self.assertIn('KILLED', first.stdout.read())
        first.stdout.close()
        self.assertEqual(first.wait(timeout=30), 0)
        self.unchanged('rule.js', 'const LIMIT = 5;\n')
        self.assertEqual(self.check('', 'rule.js', ['5 ==> BROKEN'], 'fake.py')[0], 0, 'free again afterwards')

    def test_a_run_that_is_stopped_puts_the_file_back(self):
        (self.dir / 'recording.txt').write_text('a test failed\n')
        for signum, cleaned in ((signal.SIGINT, False), (signal.SIGTERM, False), (signal.SIGHUP, False), (signal.SIGTERM, True)):
            with self.subTest(signum, cleaned=cleaned):
                run = self.start('', 'rule.js', 'fake.py', FAKE_SLEEP='1')
                run.stdin.write('5 ==> BROKEN\n')
                run.stdin.close()
                end = time.time() + 30
                while 'BROKEN' not in (self.dir / 'rule.js').read_text():
                    self.assertLess(time.time(), end)
                    time.sleep(0.02)
                if cleaned:   # a test script that runs git clean takes the backup away
                    (self.dir / 'rule.js.mutate-orig').unlink()
                run.send_signal(signum)
                self.assertEqual(run.wait(timeout=30), 128 + signum)
                run.stdout.close()
                self.unchanged('rule.js', 'const LIMIT = 5;\n')

    def test_a_signal_at_an_unlucky_moment_still_ends_it_with_the_file_back(self):
        (self.dir / 'recording.txt').write_text('a test failed\n')
        (self.dir / 'unlucky.py').write_text(UNLUCKY)
        # A closed terminal sends two signals: the second one comes while the file is written back, the first or the next time.
        for moment in ('write 1', 'write 2', 'freed'):
            with self.subTest(moment):
                run = subprocess.Popen(
                    [sys.executable, 'unlucky.py', moment, str(TOOL), '', 'rule.js'], cwd=self.dir, text=True,
                    env={**os.environ, 'MUTATE_TEST_CMD': f'"{sys.executable}" fake.py', 'FAKE_SLEEP': '0.5'},
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                run.stdin.write('5 ==> BROKEN\n' * 2)
                run.stdin.close()
                end = time.time() + 30
                while 'BROKEN' not in (self.dir / 'rule.js').read_text():
                    self.assertLess(time.time(), end)
                    time.sleep(0.02)
                if moment != 'freed':
                    run.terminate()
                self.assertEqual(run.wait(timeout=30), 128 + signal.SIGTERM)
                self.unchanged('rule.js', 'const LIMIT = 5;\n')

    def test_a_signal_while_the_tests_are_being_started_stops_them_too(self):
        (self.dir / 'unlucky.py').write_text(UNLUCKY)
        (self.dir / 'test.sh').write_text('grep BROKEN rule.js || exit 0\nexec sleep 300\n')
        run = subprocess.run(
            [sys.executable, 'unlucky.py', 'started', str(TOOL), '', 'rule.js'], cwd=self.dir, input='5 ==> BROKEN\n', text=True,
            env={**os.environ, 'MUTATE_TEST_CMD': 'sh test.sh'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        self.assertEqual(run.returncode, 128 + signal.SIGTERM)
        self.assertFalse(self.left_running())
        self.unchanged('rule.js', 'const LIMIT = 5;\n')

    @unittest.skipUnless(shutil.which('make'), 'make is not installed')
    def test_a_build_tool_builds_every_mutation_and_the_restored_file(self):
        (self.dir / 'Makefile').write_text('built.js: rule.js\n\tcp rule.js built.js\n')
        # The first build ends later than the script started: a mutation must still be newer than what that build left.
        (self.dir / 'test.sh').write_text('[ -e built.js ] || sleep 2.2\nmake built.js || exit 2\n! grep BROKEN built.js\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN', '5 ==> 6'], '', MUTATE_TEST_CMD='sh test.sh')
        self.assertEqual((code, verdicts), (1, ['KILLED', 'SURVIVED']), out)
        subprocess.run(['make', '-s', 'built.js'], cwd=self.dir, check=True, stderr=subprocess.DEVNULL)
        self.assertEqual((self.dir / 'built.js').read_text(), 'const LIMIT = 5;\n', 'the program built from the last broken rule is still there')

    def test_a_program_that_keeps_its_own_pyc_never_runs_an_earlier_mutation(self):
        (self.dir / 'test_rule.py').write_text(UNITTEST.replace('import rule\n', 'import subprocess, sys\n').replace(
            'self.assertTrue(rule.allowed(5))\n        self.assertFalse(rule.allowed(6))',
            'subprocess.run([sys.executable, "-c", "import rule; assert rule.allowed(5) and not rule.allowed(6)"], env={}, check=True)'))
        code, verdicts, out = self.check('test_rule', 'rule.py', ['n <= LIMIT ==> n >= LIMIT', 'n > 1000 ==> n < 1000'] * 4)
        self.assertEqual((code, verdicts), (1, ['KILLED', 'SURVIVED'] * 4), out)

    def test_the_file_comes_back_byte_for_byte(self):
        (self.dir / 'recording.txt').write_text('a test failed\n')
        for name, content in {
            'Windows': b'\xef\xbb\xbfconst LIMIT = 5;\r\nconst NAME = "\xe5\xae\xb3";\r\n',
            'one line pasted from Windows': b'const LIMIT = 5;\nconst NAME = 1;\r\n',
            'one line pasted into a file from Windows': b'const LIMIT = 5;\nconst NAME = 1;\r\ngo();\r\n',
        }.items():
            with self.subTest(name):
                (self.dir / 'rule.js').write_bytes(content)
                code, verdicts, out = self.check('', 'rule.js', ['5;\\nconst ==> 5;\\nBROKEN'], 'fake.py')
                self.assertEqual((code, verdicts), (0, ['KILLED']), out)
                self.assertEqual((self.dir / 'rule.js').read_bytes(), content)

    def test_lines_that_are_easy_to_get_wrong(self):
        (self.dir / 'recording.txt').write_text('a test failed\n')
        (self.dir / 'rule.js').write_text("a.join('\\n'); go(); go();\n")
        code, verdicts, out = self.check('', 'rule.js', [
            "join('\\n') ==> join('BROKEN\\n')",   # that backslash-n is in the code itself, on both sides
            'go(); go(); ==> go(); // ==>',   # the new text ends like a deletion
            ' go(); ==>',   # a deletion, its last space cut off by an editor
        ], 'fake.py')
        self.assertEqual(verdicts, ['KILLED', 'SURVIVED', 'SURVIVED'], out)
        self.assertEqual((self.dir / 'runs.log').read_text().splitlines()[-4:-1], [   # the last run is on the restored file
            "a.join('BROKEN\\n'); go(); go();", "a.join('\\n'); go(); // ==>", "a.join('\\n'); go();"])

    def test_output_that_is_not_utf8_and_a_test_path_with_a_space(self):
        (self.dir / 'my tests').mkdir()
        (self.dir / 'runner.py').write_text(
            'import pathlib, sys\nassert sys.argv[1:] == ["my tests"]\nsys.stdout.buffer.write(b"\\xff\\xfe\\n")\n'
            'sys.exit("BROKEN" in pathlib.Path("rule.js").read_text())\n')
        code, verdicts, out = self.check('my tests', 'rule.js', ['5 ==> BROKEN'], 'runner.py')
        self.assertEqual((code, verdicts), (0, ['KILLED']), out)

    def test_nothing_that_the_tests_started_is_left_running(self):
        (self.dir / 'test.sh').write_text('grep BROKEN rule.js || exit 0\nsleep 300 &\necho $! > child.pid\nwait\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], '', MUTATE_TEST_CMD='sh test.sh', MUTATE_TIMEOUT='1')
        self.assertEqual((code, verdicts), (0, ['KILLED']), out)
        self.assertIn('hung', out)
        self.assertFalse(self.left_running(), 'after a mutation that hangs')
        hangs = (self.dir / 'test.sh').read_text()
        (self.dir / 'test.sh').write_text('grep BROKEN rule.js || exit 0\nsleep 300 > server.log 2>&1 &\necho $! > child.pid\nexit 1\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], '', MUTATE_TEST_CMD='sh test.sh')
        self.assertEqual((code, verdicts), (0, ['KILLED']), out)
        self.assertFalse(self.left_running(), 'after a test that failed before it stopped its server')
        (self.dir / 'test.sh').write_text(hangs)
        for stopped, text in {'in a mutation': 'const LIMIT = 5;\n', 'in the first run, on the untouched file': 'BROKEN\n'}.items():
            with self.subTest(stopped):
                (self.dir / 'child.pid').unlink()
                (self.dir / 'rule.js').write_text(text)
                before = (self.dir / 'rule.js').stat().st_mtime_ns
                run = self.start('', 'rule.js', '', MUTATE_TEST_CMD='sh test.sh')
                run.stdin.write('5 ==> BROKEN\n')
                run.stdin.close()
                end = time.time() + 30
                while not (self.dir / 'child.pid').exists() or not (self.dir / 'child.pid').read_text().strip():
                    self.assertLess(time.time(), end)
                    time.sleep(0.02)
                run.terminate()
                self.assertEqual(run.wait(timeout=30), 128 + signal.SIGTERM)
                run.stdout.close()
                self.assertFalse(self.left_running())
                self.unchanged('rule.js', text)
                self.assertEqual((self.dir / 'rule.js').stat().st_mtime_ns == before, text == 'BROKEN\n', 'a new time only after a mutation')

    def test_a_server_that_the_first_run_left_does_not_answer_for_a_mutation(self):
        (self.dir / 'test.sh').write_text(
            'sleep 0.3\n[ -e child.pid ] && ps -o stat= -p $(cat child.pid) | grep -q "^[^Z]" && exit 0\n'   # it still has the code as it was
            'sleep 300 > server.log 2>&1 &\necho $! > child.pid\n! grep BROKEN rule.js\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], '', MUTATE_TEST_CMD='sh test.sh')
        self.assertEqual((code, verdicts), (0, ['KILLED']), out)
        self.assertFalse(self.left_running(), 'after the last run')

    def test_a_failed_test_that_spoils_the_runs_after_it_is_reported(self):
        (self.dir / 'test.sh').write_text('[ -e lock ] && exit 1\ngrep BROKEN rule.js || exit 0\ntouch lock\nexit 1\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN', '5 ==> 6'], '', MUTATE_TEST_CMD='sh test.sh')
        self.assertEqual((code, verdicts), (1, ['KILLED', 'KILLED']), out)
        self.assertIn('no longer pass', out)

    def test_a_file_changed_after_the_last_mutation_is_left_alone(self):
        (self.dir / 'test.sh').write_text('grep BROKEN rule.js && touch broke && exit 1\n[ -e broke ] || exit 0\ntouch closing\nexec sleep 300\n')
        run = self.start('', 'rule.js', '', MUTATE_TEST_CMD='sh test.sh')
        run.stdin.write('5 ==> BROKEN\n')
        run.stdin.close()
        end = time.time() + 30
        while not (self.dir / 'closing').exists():
            self.assertLess(time.time(), end)
            time.sleep(0.02)
        (self.dir / 'rule.js').write_text('newer work\n')
        run.terminate()
        self.assertEqual(run.wait(timeout=30), 128 + signal.SIGTERM)
        run.stdout.close()
        self.assertEqual((self.dir / 'rule.js').read_text(), 'newer work\n')

    def test_tests_that_passed_are_not_hung_when_a_program_they_left_holds_the_output(self):
        (self.dir / 'test.sh').write_text('grep BROKEN rule.js && sleep 300 &\nexit 0\n')
        code, verdicts, out = self.check('', 'rule.js', ['5 ==> BROKEN'], '', MUTATE_TEST_CMD='sh test.sh', MUTATE_TIMEOUT='1')
        self.assertEqual((code, verdicts), (1, ['SURVIVED']), out)

    def test_a_backup_of_a_run_that_died_stops_the_next_one(self):
        (self.dir / 'rule.py.mutate-orig').write_text(RULE)
        code, verdicts, out = self.check('test_rule', 'rule.py', ['n <= LIMIT ==> n < LIMIT'])
        self.assertEqual((code, verdicts), (1, []))
        self.assertIn('an earlier run did not finish', out)


if __name__ == '__main__':
    unittest.main()
