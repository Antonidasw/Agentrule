"""Mutation check: break each rule on purpose and see whether a test notices.

usage (from the repository root):

    python3 docs/reviews/tools/mutate-batch.py "<test paths or patterns>" <file> < mutations.txt

mutations.txt holds one mutation per line, `<old text> ==> <new text>`; a literal "\\n" in
either side stands for a newline. Each mutation is applied alone to <file> (first match only),
the given tests run, and the file is restored.

    KILLED     a test failed: the rule is guarded (good)
    SURVIVED   every test still passed: no test guards that rule
    INVALID    the mutation stopped a test suite from loading (syntax or import error):
               it proves nothing, write a mutation that still runs
    NOT FOUND  the old text is not in the file
    NO TESTS   the paths matched no test file, so the run proves nothing
    BAD LINE   the line has no " ==> "

Before any mutation the tests run once on the untouched file; if they fail, nothing is
mutated. The script exits 0 only when every mutation was KILLED.

Several paths or patterns may be given in the first argument, separated by spaces.
For a time rule, run under the time zone the rule is about, e.g. `TZ=America/New_York python3 ...`.

The test runner is set by environment variables (defaults are for Jest):

    MUTATE_TEST_CMD      the command, paths appended      default: npx jest --forceExit
    MUTATE_PATH_PREFIX   prepended to PATH (a toolchain)  e.g. /opt/homebrew/opt/node@22/bin
    MUTATE_NO_TESTS      output text meaning "no tests"   default: No tests found
    MUTATE_INVALID       output text meaning "suite did not load"   default: Test suite failed to run
    MUTATE_TIMEOUT       seconds per run; past it counts as killed (hung)   default: 180

    pytest:  MUTATE_TEST_CMD="python3 -m pytest -q" MUTATE_NO_TESTS="no tests ran" MUTATE_INVALID="ERROR collecting"
    Vitest:  MUTATE_TEST_CMD="npx vitest run" MUTATE_NO_TESTS="No test files found"  (check the
             invalid-suite text of your version: break an import on purpose once and read the output)

Python: a .pyc is trusted when the source's modification time (whole seconds) and size match, and a
mutation such as `<` to `>` keeps the size and lands in the same second. So the tests run with
PYTHONDONTWRITEBYTECODE=1, each write gets a modification time never used before, and the file's own
time is put back at the end; otherwise a stale .pyc would give a wrong verdict and keep failing the
project's tests after the run.

The untouched file is also kept as <file>.mutate-orig while the script runs and restored on
Ctrl-C or kill; if that backup is found at start, an earlier run died mid-way: compare it
with the file, restore it by hand, delete it, then run again.
"""
import os
import pathlib
import shlex
import time
import signal
import subprocess
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)

target, path = sys.argv[1], pathlib.Path(sys.argv[2])
backup = path.with_name(path.name + '.mutate-orig')
if backup.exists():
    sys.exit(f'{backup} exists: an earlier run did not finish. Restore {path} from it, delete it, run again.')

original = path.read_text(encoding='utf-8')
original_stat = path.stat()
# Every write gets a modification time no earlier write had (see the header: Python's .pyc check).
next_stamp = int(max(time.time(), original_stat.st_mtime)) + 2
prefix = os.environ.get('MUTATE_PATH_PREFIX', '')
env = dict(os.environ, PATH=(prefix + ':' if prefix else '') + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
test_cmd = shlex.split(os.environ.get('MUTATE_TEST_CMD', 'npx jest --forceExit'))
no_tests_mark = os.environ.get('MUTATE_NO_TESTS', 'No tests found')
invalid_mark = os.environ.get('MUTATE_INVALID', 'Test suite failed to run')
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


def on_signal(signum, _frame):
    restore_final()
    backup.unlink(missing_ok=True)
    sys.exit(128 + signum)


def run_tests():
    """Returns 'pass', 'fail', 'invalid', 'none' or 'hung'."""
    try:
        run = subprocess.run(
            [*test_cmd, *target.split()],
            capture_output=True, text=True, env=env, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 'hung'
    out = run.stdout + run.stderr
    if no_tests_mark in out:
        return 'none'
    if invalid_mark in out:
        return 'invalid'
    return 'pass' if run.returncode == 0 else 'fail'


baseline = run_tests()
if baseline != 'pass':
    sys.exit(f'baseline: the tests do not pass on the untouched file ({baseline}); nothing was mutated.')

backup.write_text(original, encoding='utf-8')
signal.signal(signal.SIGINT, on_signal)
signal.signal(signal.SIGTERM, on_signal)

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
                write(original.replace(old, new, 1))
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
