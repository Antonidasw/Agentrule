"""Mutation check: break each rule on purpose and see whether a test notices.

usage (from the repository root):

    python3 docs/reviews/tools/mutate-batch.py "<test paths or patterns>" <file> < mutations.txt

mutations.txt holds one mutation per line, `<old text> ==> <new text>`; a literal "\\n" in
either side stands for a newline. Each mutation is applied alone to <file> (first match only),
the given tests run, and the file is restored.

    KILLED     a test failed: the rule is guarded (good)
    SURVIVED   every test still passed: no test guards that rule
    INVALID    the mutation stopped a test suite from loading (syntax or import error), broke what
               runs before or after all tests, or the runner failed although no test did (a config
               or plugin that does not load, a coverage threshold): it proves nothing, write a
               mutation that still runs
    NOT FOUND  the old text is not in the file
    NO TESTS   the paths matched no test file, so the run proves nothing
    BAD LINE   the line has no " ==> "

Before any mutation the tests run once on the untouched file; if they fail, nothing is
mutated. The script exits 0 only when every mutation was KILLED.

Run it in a checkout nobody else is using (your own git worktree): while it runs the file holds a
broken rule, and another session there would test it, or commit it.

Several paths or patterns may be given in the first argument, separated by spaces.
For a time rule, run under the time zone the rule is about, e.g. `TZ=America/New_York python3 ...`.

The test runner is set by environment variables:

    MUTATE_TEST_CMD      the command, paths appended      default: npx jest --forceExit --ci --coverage=false
    MUTATE_PATH_PREFIX   prepended to PATH (a toolchain)  e.g. /opt/homebrew/opt/node@22/bin
    MUTATE_NO_TESTS      output meaning "no tests"               plain text; it replaces the default, which
    MUTATE_INVALID       output meaning "a suite did not load"   knows Jest, pytest, Vitest and unittest
    MUTATE_TIMEOUT       seconds per run; past it counts as killed (hung)   default: 180

    pytest:  MUTATE_TEST_CMD="python3 -m pytest -q"   (with pytest-cov add --no-cov)
    Vitest:  MUTATE_TEST_CMD="env CI=true npx vitest run --coverage.enabled=false"
    Keep the runner's default reporter: "a test failed" is read from its output. --ci and CI=true keep it from
    writing new snapshots of a broken rule (Vitest 4 and 5 then also stop on an obsolete one: remove it first);
    coverage is off because a missed threshold is not a failed test.
    another runner: break an import on purpose, then a name, and set MUTATE_INVALID to a text that both runs
    print and a failed test does not ("could not compile" for cargo, " failed]" for Go); without it a mutation
    that only stops the suite from loading would count as KILLED

Python: a .pyc is trusted when the source's modification time (whole seconds) and size match, and a
mutation such as `<` to `>` keeps the size and lands in the same second. So the tests run with
PYTHONDONTWRITEBYTECODE=1, each write gets a modification time never used before, and the file's own
time is put back at the end; otherwise a stale .pyc would give a wrong verdict and keep failing the
project's tests after the run.

The untouched file is also kept as <file>.mutate-orig while the script runs and restored on
Ctrl-C, kill or a closed terminal; if that backup is found at start, an earlier run died mid-way: compare it
with the file, restore it by hand, delete it, then run again.
"""
import os
import pathlib
import re
import shlex
import time
import signal
import subprocess
import sys

try:
    import fcntl
except ImportError:   # Windows
    fcntl = None

# "Ran 0 tests" and then "FAILED": setUpClass or setUpModule failed.
NO_TESTS = r'No tests found(, exiting| related to)|no tests ran in \d|No test files found, exiting|Ran 0 tests in \S+\n\n(?!FAILED)'
INVALID = (
    r'Test suite failed to run|Jest failed to parse a file|SyntaxError: .+\.\w+: .*\(\d+:\d+\)'   # Jest
    r'|error TS\d+: |Caused by:\s+Syntax Error'   # Jest with ts-jest or SWC
    r'|ERROR collecting|while loading conftest|INTERNALERROR>'   # pytest
    r'|Failed Suites|Transform failed with|Failed to parse source for|Roll(up|down)Error: Parse failure'   # Vitest
    r'|Failed to import test module|, in loadTestsFromName\b'   # unittest: found by discover, or named
)
KNOWN = r'\b(jest|vitest|pytest|unittest)\b'
FAILED = r'\b[1-9]\d* failed\b|\bFAILED\b|\bERROR \S+::'   # what these four print when a test failed

if len(sys.argv) != 3:
    sys.exit(__doc__)

target, path = sys.argv[1], pathlib.Path(sys.argv[2])
if fcntl:   # held until this script ends: two runs in one checkout would count each other's broken rules as kills
    here = pathlib.Path.cwd()
    folder = os.open(next((p for p in (here, *here.parents) if os.path.exists(p / '.git')), here), os.O_RDONLY)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('another mutation check is running in this checkout: wait for it, or use your own worktree.')
    except OSError:   # a file system without locks
        pass

backup = path.with_name(path.name + '.mutate-orig')
if backup.exists():
    sys.exit(f'{backup} exists: an earlier run did not finish. Restore {path} from it, delete it, run again.')

original = path.read_text(encoding='utf-8')
original_stat = path.stat()
# Every write gets a modification time no earlier write had (see the header: Python's .pyc check).
next_stamp = int(max(time.time(), original_stat.st_mtime)) + 2
prefix = os.environ.get('MUTATE_PATH_PREFIX', '')
env = dict(os.environ, PATH=(prefix + ':' if prefix else '') + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
test_cmd = shlex.split(os.environ.get('MUTATE_TEST_CMD', 'npx jest --forceExit --ci --coverage=false'))
known_runner = re.search(KNOWN, ' '.join(test_cmd))
no_tests_mark = re.compile(re.escape(os.environ.get('MUTATE_NO_TESTS', '')) or NO_TESTS)
invalid_mark = re.compile(re.escape(os.environ.get('MUTATE_INVALID', '')) or INVALID)
timeout = int(os.environ.get('MUTATE_TIMEOUT', '180'))


def write(text):
    global next_stamp
    path.write_text(text, encoding='utf-8')
    os.utime(path, (next_stamp, next_stamp))
    next_stamp += 2


def restore():
    write(original)


def restore_final():
    path.write_text(original, encoding='utf-8')
    os.utime(path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))


def compiles(text):
    try:
        compile(text, str(path), 'exec', dont_inherit=True)
        return True
    except (SyntaxError, ValueError):
        return False


def on_signal(signum, _frame):
    restore_final()
    backup.unlink(missing_ok=True)
    sys.exit(128 + signum)


def run_tests():
    """Returns 'pass', 'fail', 'invalid', 'none' or 'hung'."""
    try:
        run = subprocess.run(
            [*test_cmd, *target.split()],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=timeout,   # our stdin is the list
        )
    except subprocess.TimeoutExpired:
        return 'hung'
    out = re.sub(r'\x1b\[[0-9;]*m', '', run.stdout + run.stderr)   # Vitest 4 and 5 colour their output in a pipe too
    if no_tests_mark.search(out):
        return 'none'
    if run.returncode == 0:
        return 'pass'
    if invalid_mark.search(out) or (known_runner and not re.search(FAILED, out)):
        return 'invalid'
    return 'fail'


baseline = run_tests()
if baseline != 'pass':
    sys.exit(f'baseline: the tests do not pass on the untouched file ({baseline}); nothing was mutated.')

backup.write_text(original, encoding='utf-8')
signal.signal(signal.SIGINT, on_signal)
signal.signal(signal.SIGTERM, on_signal)
if hasattr(signal, 'SIGHUP') and signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:   # the terminal is closed; nohup ignores it
    signal.signal(signal.SIGHUP, on_signal)

counts = {}
survivors = []
try:
    for raw in sys.stdin.read().splitlines():
        if not raw.strip():
            continue
        if ' ==> ' not in raw:
            verdict = 'BAD LINE'
        else:
            old, new = [part.replace('\\n', '\n') for part in raw.split(' ==> ', 1)]
            matches = original.count(old)
            if matches == 0:
                verdict = 'NOT FOUND'
            else:
                if matches > 1:
                    raw += f'   [{matches} matches: only the first was changed]'
                mutated = original.replace(old, new, 1)
                if path.suffix == '.py' and compiles(original) and not compiles(mutated):
                    result = 'invalid'   # a test that imports the file itself would only show up as failed
                else:
                    write(mutated)
                    try:
                        result = run_tests()
                    finally:
                        restore()
                verdict = {
                    'fail': 'KILLED', 'hung': 'KILLED', 'pass': 'SURVIVED',
                    'invalid': 'INVALID', 'none': 'NO TESTS',
                }[result]
                if result == 'hung':
                    raw += '   [hung: counted as killed]'
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict != 'KILLED':
            survivors.append(f'{verdict} | {raw}')
        print(f'{verdict:<10} |', raw, flush=True)
finally:
    restore_final()
    backup.unlink(missing_ok=True)

print('counts:', ', '.join(f'{k} {v}' for k, v in sorted(counts.items())) or 'no mutations')
if survivors:
    print('not killed:')
    for line in survivors:
        print('  ' + line)
sys.exit(0 if counts and set(counts) == {'KILLED'} else 1)
