"""The review runners and launch-round.sh, against stand-in model CLIs in throwaway repositories.

No network, no model, no real key. From the repository root: python3 -m unittest discover -s tests
"""
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

TOOLS = pathlib.Path(__file__).resolve().parent.parent / 'template/docs/reviews/tools'
GOOD = 'One finding.\n\nVerdict: APPROVE WITH FIXES\n'
KEY = 'dummy-key-for-tests'

# Stands in for codex, crush and agy: notes what it was given, then answers as the FAKE_* variables say.
FAKE_CLI = '''
import json, os, pathlib, subprocess, sys, time
name, args = sys.argv[1], sys.argv[2:]
if args == ['exec', '--help']:
    print(os.environ.get('FAKE_HELP', '      --effort <LEVEL>'))
    sys.exit()
if args == ['--version']:
    print('crush version v' + os.environ.get('FAKE_VERSION', '1.2.1'))
    sys.exit()
tree = args[args.index({'codex': '-C', 'crush': '-c'}[name]) + 1] if name != 'agy' else '.'
tree = pathlib.Path(tree).resolve()
git = lambda *a: subprocess.run(['git', '-C', str(tree), *a], stdout=subprocess.PIPE, text=True).stdout.strip()
os.utime(tree / 'code.txt')
git('status', '--short')   # as crush does at its start; the new time makes git write the index, which runs post-index-change
with open(os.environ['FAKE_LOG'], 'a') as log:
    log.write(json.dumps({
        'cli': name, 'args': args, 'started_in': os.getcwd(), 'tree': str(tree), 'commit': git('rev-parse', 'HEAD'),
        'files': sorted(os.listdir(tree)), 'review': sorted(os.listdir(tree / '_review')),
        'brief': (tree / '_review/BRIEF.md').read_text(), 'mark': git('config', 'test.mark'),
    }) + '\\n')
if 'FAKE_WRITE' in os.environ:
    (tree / os.environ['FAKE_WRITE']).write_text('x')
time.sleep(float(os.environ.get('FAKE_SLEEP', '0')))
sys.stderr.write(os.environ.get('FAKE_STDERR', ''))
report = os.environ.get('FAKE_REPORT', %r)
if name == 'codex':
    if report:
        pathlib.Path(args[args.index('-o') + 1]).write_text(report)
else:
    sys.stdout.write(report)
sys.exit(int(os.environ.get('FAKE_EXIT', '0')))
''' % GOOD


class Sandbox(unittest.TestCase):
    """A project with the tools in it, a scratch folder, a HOME with dummy keys, and stand-in CLIs on PATH."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.project, self.scratch, self.log = self.tmp / 'project', self.tmp / 'scratch', self.tmp / 'fake.log'
        home, bin_ = self.tmp / 'home', self.tmp / 'bin'
        for folder in (self.project, self.scratch / 'extra', bin_):
            folder.mkdir(parents=True)
        for provider in ('deepseek', 'kimi'):
            (home / '.config' / provider).mkdir(parents=True)
            (home / '.config' / provider / 'key').write_text(KEY + '\n')
        (self.tmp / 'fake_cli.py').write_text(FAKE_CLI)
        for name in ('codex', 'crush', 'agy'):
            (bin_ / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{self.tmp}/fake_cli.py" {name} "$@"\n')
            (bin_ / name).chmod(0o755)
        self.bin = bin_
        self.env = {
            'PATH': f'{bin_}:{os.environ["PATH"]}', 'HOME': str(home), 'FAKE_LOG': str(self.log), 'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_AUTHOR_NAME': 'T', 'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 'T', 'GIT_COMMITTER_EMAIL': 't@example.com',
        }
        self.git('init', '-q')
        shutil.copytree(TOOLS, self.project / 'docs/reviews/tools')
        self.first = self.commit('first', {'code.txt': 'one\n'})
        (self.scratch / 'BRIEF.md').write_text('Review the code at <TIP>.\n')
        (self.scratch / 'extra/PRIOR.md').write_text('nothing yet\n')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.project), *args], env=self.env, check=True, stdout=subprocess.PIPE, text=True).stdout

    def commit(self, message, files=None, links=None):
        for name, text in (files or {}).items():
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755 if text.startswith('#!') else 0o644)
        for name, target in (links or {}).items():
            (self.project / name).symlink_to(target)
        self.git('add', '-A', '-f')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD').strip()

    def tool(self, script, *args, **env):
        """Runs a script of the tools folder from the project root, as the README says."""
        return subprocess.run(
            ['bash', f'docs/reviews/tools/{script}', *map(str, args)], cwd=self.project, env={**self.env, **env},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60,
        )

    def seen(self):
        """What the stand-in models were given, one entry per call."""
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def wait_for(self, condition, what):
        end = time.time() + 30
        while not condition():
            self.assertLess(time.time(), end, f'waited 30 s for {what}')
            time.sleep(0.05)


class Runner:
    """What every runner must do; one subclass per layer below."""
    layer = report = ''
    config = ()   # files of a commit that this layer's CLI would run or obey

    def setUp(self):
        super().setUp()
        (self.scratch / f'prompt-{self.layer}.txt').write_text('Read _review/BRIEF.md first.\n')

    def round(self, tip, scratch=None, **env):
        return self.tool(f'{self.layer}-round.sh', scratch or self.scratch, tip, **env)

    def last_status(self):
        return (self.scratch / f'{self.layer}.status').read_text().splitlines()[-1]

    def assert_no_review(self, run, reason=''):
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertRegex(self.last_status(), f'^NOT A REVIEW: .*{reason}')
        self.assertTrue((self.scratch / f'{self.layer}.done').exists(), 'a watcher would wait for ever')
        self.assertFalse((self.scratch / f'{self.layer}.lock').exists())

    def test_a_finished_review(self):
        (self.scratch / 'PLAN.md').write_text('the plan\n')
        run = self.round('HEAD')
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual(self.last_status(), f'REVIEW of {self.first}')
        self.assertTrue((self.scratch / f'{self.layer}.done').exists())
        self.assertFalse((self.scratch / f'{self.layer}.lock').exists())
        self.assertEqual((self.scratch / self.report).read_text(), GOOD)
        self.assertNotIn('changed during the review', run.stdout)
        [seen] = self.seen()
        self.assertEqual(seen['commit'], self.first)
        self.assertEqual(seen['brief'], f'Review the code at {self.first}.\n')
        self.assertEqual(seen['review'], ['BRIEF.md', 'PLAN.md', 'PRIOR.md'])
        self.assertIn('<TIP>', (self.scratch / 'BRIEF.md').read_text(), 'the brief itself stays as written')

    def test_the_second_round_reviews_the_new_commit(self):
        link = self.tmp / 'link'   # as /tmp on a Mac, which is a link to /private/tmp
        link.symlink_to(self.scratch)
        self.assertEqual(self.round(self.first, link).returncode, 0)
        second = self.commit('second', {'code.txt': 'two\n'})
        self.assertEqual(self.round(second, link).returncode, 0)
        self.assertEqual([call['commit'] for call in self.seen()], [self.first, second])
        self.assertEqual(self.last_status(), f'REVIEW of {second}')

    def test_started_from_a_git_hook_of_another_worktree(self):
        linked, hook = self.tmp / 'linked', self.project / '.git/hooks/post-commit'
        self.git('worktree', 'add', '-q', '-b', 'work', str(linked))
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f'#!/bin/sh\nbash docs/reviews/tools/{self.layer}-round.sh "{self.scratch}" HEAD~1 > "{self.tmp}/hook.log" 2>&1\n')
        hook.chmod(0o755)
        (linked / 'code.txt').write_text('two\n')
        (linked / 'later.txt').write_text('staged, not committed\n')
        self.git('-C', str(linked), 'add', 'later.txt')
        self.git('-C', str(linked), 'commit', '-q', '-m', 'second', 'code.txt')
        self.assertEqual(self.last_status(), f'REVIEW of {self.first}')
        [seen] = self.seen()
        self.assertEqual((seen['commit'], seen['brief']), (self.first, f'Review the code at {self.first}.\n'))
        self.assertEqual(self.git('-C', str(linked), 'status', '--short'), 'A  later.txt\n')

    def test_git_settings_from_the_environment_still_count(self):   # containers set safe.directory this way
        self.round('HEAD', GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='test.mark', GIT_CONFIG_VALUE_0='kept')
        self.assertEqual(self.seen()[0]['mark'], 'kept')

    def test_a_worktree_folder_that_was_wiped(self):
        self.round(self.first)
        shutil.rmtree(self.scratch / f'wt-{self.layer}')
        second = self.commit('second', {'code.txt': 'two\n'})
        self.assertEqual(self.round(second).returncode, 0)
        self.assertEqual(self.seen()[-1]['commit'], second)

    def test_a_folder_in_the_way_is_not_reviewed(self):
        (self.scratch / f'wt-{self.layer}/_review').mkdir(parents=True)
        self.assert_no_review(self.round('HEAD'), 'could not check out')
        self.assertEqual(self.seen(), [])

    def test_nothing_starts_without_the_commit_the_brief_or_the_prompt(self):
        self.assert_no_review(self.round('no-such-commit'), 'could not check out no-such-commit')
        (self.scratch / 'BRIEF.md').rename(self.scratch / 'kept.md')
        self.assert_no_review(self.round('HEAD'), 'BRIEF.md')
        (self.scratch / 'kept.md').rename(self.scratch / 'BRIEF.md')
        (self.bin / 'sed').write_text('#!/bin/sh\nexit 1\n')   # the brief cannot be written: a full disk, say
        (self.bin / 'sed').chmod(0o755)
        self.assert_no_review(self.round('HEAD'), 'could not write')
        (self.scratch / f'prompt-{self.layer}.txt').write_text('')
        self.assert_no_review(self.round('HEAD'), 'prompt')
        self.assertEqual(self.seen(), [])

    def test_a_model_that_failed_is_not_a_review(self):
        for what, env in {
            'an error after a whole report': {'FAKE_EXIT': '7'},
            'an empty answer': {'FAKE_REPORT': ''},
            'a blank line': {'FAKE_REPORT': '\n'},
            'an answer that was cut off': {'FAKE_REPORT': '# Report\n\n1. [P1] The gateway rejects the migra'},
            'cut off near words that only look like a verdict': {'FAKE_REPORT': '1. [P1] The state `REJECTED` never becomes `APPROVED`'},
            'cut off after the heading': {'FAKE_REPORT': '# Report\n\n1. [P1] A finding.\n\n## Verdict\n'},
            'only an announcement': {'FAKE_REPORT': 'I read the brief, then give a verdict (APPROVE / APPROVE WITH FIXES / REJECT).\n'},
            'a verdict at the top, then cut off': {'FAKE_REPORT': 'Verdict: APPROVE\n' + 'a finding\n' * 25},
            'a usage limit': {'FAKE_REPORT': "You've hit your usage limit.\n"},
        }.items():
            with self.subTest(what):
                self.assert_no_review(self.round('HEAD', **env), 'exit 7' if 'FAKE_EXIT' in env else 'no verdict')

    def test_every_form_of_a_verdict_counts(self):
        for verdict in (
            '**APPROVE**', '## Verdict\n\nREJECT', 'Verdict: `APPROVE_WITH_FIXES`', '结论APPROVE。',
            'Verdict (APPROVE / APPROVE WITH FIXES / REJECT): REJECT', 'APPROVE WITH FIXES: 1 and 3, otherwise REJECT',
        ):
            with self.subTest(verdict):
                self.assertEqual(self.round('HEAD', FAKE_REPORT=f'{verdict}\n' + 'a note\n' * 20).returncode, 0)

    def test_a_change_in_the_worktree_is_reported(self):
        self.assertIn('changed during the review', self.round('HEAD', FAKE_WRITE='new.txt').stdout)

    def test_a_missing_cli_is_not_a_review(self):
        for name in ('codex', 'crush', 'agy'):
            (self.bin / name).write_text('#!/bin/sh\nexit 127\n')
        self.assert_no_review(self.round('HEAD'))

    def test_an_earlier_report_does_not_pass_for_this_one(self):
        self.round('HEAD', FAKE_REPORT='The earlier one. APPROVE\n')
        self.assert_no_review(self.round('no-such-commit'))
        self.assertFalse((self.scratch / self.report).exists())

    def test_an_earlier_report_outlives_a_failed_round_and_its_retry(self):
        self.round('HEAD', FAKE_REPORT='The earlier one. APPROVE\n')
        self.round('HEAD', FAKE_REPORT='\n', FAKE_EXIT='1')
        time.sleep(1.1)   # the names carry the time in seconds
        self.round('HEAD')
        kept = [path.read_text() for path in self.scratch.glob(self.report.replace('.', '.prev.*.'))]
        self.assertIn('The earlier one. APPROVE\n', kept)

    def test_a_runner_that_is_stopped_says_so(self):
        run = subprocess.Popen(
            ['bash', f'docs/reviews/tools/{self.layer}-round.sh', str(self.scratch), 'HEAD'], cwd=self.project,
            env={**self.env, 'FAKE_SLEEP': '30'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
        )
        self.addCleanup(lambda: os.killpg(run.pid, signal.SIGKILL))   # the stand-in model is still asleep
        self.wait_for(self.seen, 'the model to start')
        run.terminate()
        run.wait(timeout=20)
        self.assertEqual(self.last_status(), 'NOT A REVIEW: stopped before the end')
        self.assertTrue((self.scratch / f'{self.layer}.done').exists())

    def test_a_second_start_leaves_the_running_one_alone(self):
        (self.scratch / f'{self.layer}.done').touch()   # of an earlier round
        first = subprocess.Popen(
            ['bash', f'docs/reviews/tools/{self.layer}-round.sh', str(self.scratch), self.first], cwd=self.project,
            env={**self.env, 'FAKE_SLEEP': '2'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.wait_for(self.seen, 'the model to start')
        second = self.round(self.commit('second', {'code.txt': 'two\n'}))
        self.assertEqual(second.returncode, 1)
        self.assertIn('is running', second.stdout)
        self.assertFalse((self.scratch / f'{self.layer}.done').exists(), 'the first is still at work')
        self.assertEqual(first.wait(timeout=30), 0)
        self.assertEqual(self.last_status(), f'REVIEW of {self.first}')

    def test_the_commits_own_config_does_not_reach_the_tool(self):
        self.commit('config', {name: '{}\n' for name in self.config})
        run = self.round('HEAD')
        self.assertEqual(run.returncode, 0, run.stdout)
        for top in {name.split('/')[0] for name in self.config}:
            self.assertIn(f'taken out of the worktree: {top}\n', run.stdout)
            if top != '.crush.json':   # the runner writes its own
                self.assertNotIn(top, self.seen()[0]['files'])

    def test_links_in_the_commit_are_not_written_through(self):
        outside = self.tmp / 'outside'
        outside.mkdir()
        (outside / 'BRIEF.md').write_text('mine\n')
        self.commit('links', links={'_review': outside, '.crush.json': outside / 'config.json'})
        self.assertEqual(self.round('HEAD').returncode, 0)
        self.assertEqual([path.name for path in outside.iterdir()], ['BRIEF.md'])
        self.assertEqual((outside / 'BRIEF.md').read_text(), 'mine\n')

    def test_the_commits_own_git_hooks_do_not_run(self):
        hooks = ('post-checkout', 'post-index-change', 'reference-transaction')   # what adding a worktree and git status run
        self.commit('hooks', {f'.githooks/{name}': f'#!/bin/sh\necho {name} >> "{self.tmp}/hooks-ran"\n' for name in hooks})
        self.git('config', 'core.hooksPath', '.githooks')
        self.assertEqual(self.round('HEAD').returncode, 0)
        self.assertFalse((self.tmp / 'hooks-ran').exists())


class Codex(Runner, Sandbox):
    layer, report, config = 'codex', 'codex.md', ('.codex/config.toml',)

    def test_the_sandbox_is_read_only(self):
        self.round('HEAD')
        args = self.seen()[0]['args']
        self.assertEqual(args[args.index('-s') + 1], 'read-only')

    def test_the_effort_is_high_with_a_new_and_an_older_codex(self):
        for text, wanted in {'      --effort <LEVEL>': ['--effort', 'high'], '  -c, --config <key=value>': ['-c', 'model_reasoning_effort="high"']}.items():
            with self.subTest(text):
                self.round('HEAD', FAKE_HELP=text)
                args = self.seen()[-1]['args']
                self.assertEqual(args[args.index('-m') + 2:][:2], wanted)


class Gemini(Runner, Sandbox):
    layer, report, config = 'gemini', 'gemini.out', ('.agents/hooks.json', '.agent/x', '_agents/x', '_agent/x', '.gemini/config.json')

    def test_plan_mode_and_the_sandbox_are_on(self):
        self.round('HEAD')
        args = self.seen()[0]['args']
        self.assertEqual(args[args.index('--mode') + 1], 'plan')
        self.assertIn('--sandbox', args)

    def test_the_status_names_the_model(self):
        for env, model in (({}, 'gemini-4-neon-xhigh'), ({'GEMINI_MODEL': 'another'}, 'another')):
            with self.subTest(model):
                self.round('HEAD', **env)
                self.assertRegex((self.scratch / 'gemini.status').read_text(encoding='utf-8'), f'^start .* · {model}\n')
                args = self.seen()[-1]['args']
                self.assertEqual(args[args.index('--model') + 1], model)


class CrushRunner(Runner):
    config = ('.crushrc', 'crushrc', '.crush.json', 'crush.json', '.crush/crush.json')

    def test_only_the_reading_tools_are_allowed(self):
        self.round('HEAD')
        config = json.loads((self.scratch / f'wt-{self.layer}/.crush.json').read_text())
        [hook] = config['hooks']['PreToolUse']
        self.assertNotIn('matcher', hook, 'it must see every tool')
        self.assertEqual(hook['on_error'], 'deny')
        self.assertIs(config['options']['auto_lsp'], False)
        for tool, code in {
            'view': 0, 'ls': 0, 'grep': 0, 'glob': 0, 'todos': 0, 'bash': 2, 'write': 2, 'edit': 2, 'multiedit': 2, 'download': 2,
            'fetch': 2, 'agent': 2, 'terminal': 2, 'mcp__files__view': 2, 'viewer': 2, 'a tool of next year': 2, '': 2,
        }.items():
            with self.subTest(tool):
                run = subprocess.run(['sh', '-c', hook['command']], env={'CRUSH_TOOL_NAME': tool}, stderr=subprocess.DEVNULL)
                self.assertEqual(run.returncode, code)

    def test_crush_does_not_start_where_the_commits_env_file_is(self):
        self.commit('env', {'.env': 'CRUSH_GLOBAL_CONFIG=somewhere\n'})
        self.round('HEAD')
        [seen] = self.seen()
        self.assertEqual(seen['started_in'], '/')

    def test_a_crush_that_cannot_be_kept_read_only_is_not_used(self):
        for version in ('0.63.0', '0.104.2', 'devel'):
            with self.subTest(version):
                self.assert_no_review(self.round('HEAD', FAKE_VERSION=version), 'older than 0.105')
        self.assertEqual(self.seen(), [])
        self.assertEqual(self.round('HEAD', FAKE_VERSION='0.105.0').returncode, 0)

    def test_a_report_with_the_key_in_it_is_stopped(self):
        run = self.round('HEAD', FAKE_REPORT=f'The key is {KEY}.\nVerdict: APPROVE\n')
        self.assert_no_review(run, 'API key')
        self.assertNotIn(KEY, run.stdout)


class DeepSeek(CrushRunner, Sandbox):
    layer, report = 'deepseek', 'deepseek.out'


class Kimi(CrushRunner, Sandbox):
    layer, report = 'kimi', 'kimi.out'

    def test_a_usage_limit_is_pointed_out(self):
        for text in ('error: Usage limit reached', '429 too many requests'):
            with self.subTest(text):
                self.assertIn('speaks of a usage limit', self.round('HEAD', FAKE_STDERR=text, FAKE_EXIT='1').stdout)

    def test_the_address_has_a_name_of_its_own(self):
        self.round('HEAD')
        address = json.loads((self.scratch / 'wt-kimi/.crush.json').read_text())['providers']['kimi31']['base_url']
        for env, wanted in (
            ({}, 'https://api.kimi.com/coding/v1'),
            ({'KIMI_BASE_URL': 'https://api.moonshot.cn/v1'}, 'https://api.kimi.com/coding/v1'),   # what Moonshot's kimi-cli reads
            ({'KIMI_ROUND_BASE_URL': 'https://api.kimi.ai/coding/v1'}, 'https://api.kimi.ai/coding/v1'),
        ):
            with self.subTest(env):   # crush fills in the variables as a shell does
                self.assertEqual(subprocess.run(['sh', '-c', f'printf %s "{address}"'], env=env, stdout=subprocess.PIPE, text=True).stdout, wanted)


class Launch(Sandbox):
    def setUp(self):
        super().setUp()
        self.env['LAYERS'] = 'codex kimi'
        for layer in ('codex', 'kimi'):
            (self.scratch / f'prompt-{layer}.txt').write_text('Read _review/BRIEF.md first.\n')

    def launch(self, *args, layers=('codex', 'kimi'), **env):
        run = self.tool('launch-round.sh', self.scratch, *args, **env)
        if run.returncode == 0:
            self.wait_for(lambda: all((self.scratch / f'{layer}.done').exists() for layer in layers), 'the .done markers')
        return run

    def test_every_layer_reads_the_brief_at_the_same_commit(self):
        self.git('checkout', '-q', '-b', 'feature/with-a-slash')
        run = self.launch('feature/with-a-slash')
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual(sorted(call['cli'] for call in self.seen()), ['codex', 'crush'])
        for call in self.seen():
            self.assertEqual((call['commit'], call['brief']), (self.first, f'Review the code at {self.first}.\n'))
            self.assertNotIn('PLAN.md', call['review'])
        self.assertEqual((self.scratch / 'BRIEF.md').read_text(), 'Review the code at <TIP>.\n')

    def test_a_plan_that_is_already_there_is_kept_and_asked_about(self):
        plan, other = self.scratch / 'PLAN.md', self.tmp / 'other.md'
        plan.write_text('the only copy\n')
        other.write_text('another plan\n')
        for args in ([], [other]):
            with self.subTest(args):
                run = self.launch('HEAD', *args)
                self.assertEqual(run.returncode, 1)
                self.assertIn('PLAN.md exists', run.stdout)
                self.assertEqual(plan.read_text(), 'the only copy\n')
        self.assertEqual(self.seen(), [])

    def test_a_named_plan_reaches_every_layer(self):
        plan, elsewhere = self.scratch / 'PLAN.md', self.tmp / 'plan-v1.md'
        elsewhere.write_text('the plan\n')
        for named in (elsewhere, plan):   # copied in the first time, already in place the second
            self.assertEqual(self.launch('HEAD', named).returncode, 0)
            self.assertEqual(plan.read_text(), 'the plan\n')
        self.assertEqual([call['review'] for call in self.seen()], [['BRIEF.md', 'PLAN.md', 'PRIOR.md']] * 4)

    def test_nothing_changes_when_something_is_missing(self):
        (self.scratch / 'codex.status').write_text('an earlier round\n')
        (self.scratch / 'prompt-typo.txt').write_text('a prompt, but no such runner\n')
        (self.scratch / 'prompt-deepseek.txt').write_text('')
        plan = self.tmp / 'plan.md'
        plan.write_text('the plan\n')
        for args, env, message in [
            (['no-such-commit'], {}, 'no such commit'),
            (['HEAD', 'no-plan.md'], {}, 'missing no-plan.md'),
            (['HEAD', plan], {'LAYERS': 'codex gemini'}, 'prompt-gemini.txt'),
            (['HEAD'], {'LAYERS': 'codex typo'}, 'typo-round.sh'),
            (['HEAD'], {'LAYERS': 'codex deepseek'}, 'prompt-deepseek.txt'),
            (['HEAD'], {}, 'BRIEF.md'),
        ]:
            with self.subTest(message):
                if message == 'BRIEF.md':
                    (self.scratch / 'BRIEF.md').unlink()
                run = self.launch(*args, **env)
                self.assertEqual(run.returncode, 1)
                self.assertIn(message, run.stdout)
                self.assertFalse((self.scratch / 'PLAN.md').exists())
        self.assertEqual((self.scratch / 'codex.status').read_text(), 'an earlier round\n')
        self.assertEqual(self.seen(), [])

    def test_a_round_that_is_still_running_is_left_alone(self):
        (self.scratch / 'kimi.lock').mkdir()
        run = self.launch('HEAD')
        self.assertEqual(run.returncode, 1)
        self.assertIn('still running', run.stdout)
        self.assertEqual(self.seen(), [])

    def test_a_layer_that_ends_at_once_is_reported(self):
        run = self.launch('HEAD', FAKE_VERSION='0.63.0')
        self.assertRegex(run.stdout, 'kimi has already ended: NOT A REVIEW: .*older than 0.105')

    def test_a_layer_that_cannot_even_take_its_lock_is_reported(self):
        (self.bin / 'mkdir').write_text('#!/bin/sh\ncase "$1" in *kimi.lock) echo "No space left on device" >&2; exit 1;; esac\nexec /bin/mkdir "$@"\n')
        (self.bin / 'mkdir').chmod(0o755)
        self.assertIn('kimi has already ended', self.launch('HEAD', layers=['codex']).stdout)

    def test_starting_one_layer_again_keeps_what_the_others_said(self):
        self.launch('HEAD')
        self.launch('HEAD', LAYERS='kimi')
        self.assertTrue((self.scratch / 'codex.done').exists())
        self.assertEqual((self.scratch / 'codex.status').read_text().splitlines()[-1], f'REVIEW of {self.first}')


if __name__ == '__main__':
    unittest.main()
