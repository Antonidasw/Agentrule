"""The settings files for Claude Code: valid, in a form it obeys, and in step with RULE.md §4.1.

What Claude Code does with them was tried out with Claude Code itself; here they are only kept from drifting.
"""
import fnmatch
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULE = (ROOT / 'template/RULE.md').read_text(encoding='utf-8')
PROJECT, GLOBAL = 'template/.claude/settings.json', 'global/settings.json'


def ask(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))['permissions']['ask']


def asks(path, tool, text):
    """Roughly as Claude Code matches: * is any text, `git push *` is also the bare command, a folder is all that is in it."""
    patterns = [m.group(1) for m in (re.fullmatch(rf'{tool}\((?:\*\*/)?(.+)\)', rule) for rule in ask(path)) if m]
    return any(fnmatch.fnmatchcase(text, p) or text == p.removesuffix(' *') or text.startswith(p.rstrip('/') + '/') for p in patterns)


class Settings(unittest.TestCase):
    def test_the_form_of_the_rules(self):
        # A path without **/ in front may hold only in the project's top folder; {a,b} and [x] match no file of that name.
        for path, form in ((PROJECT, r'Edit\(\*\*/[^(){}\[\]]+\)'), (GLOBAL, r'(Bash|PowerShell)\([^(){}\[\]]+\)')):
            for rule in ask(path):
                with self.subTest(rule):
                    self.assertRegex(rule, f'^{form}$')

    def test_the_project_file_covers_the_rule_files_and_tool_configs_of_RULE(self):
        named = re.findall(r'^- (?:\*\*The rules themselves|\*\*Files that make a tool run).*$', RULE, re.M)
        self.assertEqual(len(named), 2)
        paths = [p for p in re.findall(r'`([^`]+)`', ' '.join(named)) if not p.startswith('{{') and p != '.claude/**']
        self.assertGreater(len(paths), 15)
        folders = ('agents', 'commands', 'hooks', 'output-styles', 'rules', 'skills', 'workflows')
        for path in [*paths, 'AGENTS.override.md', 'CLAUDE.local.md', '.env', '.env.local', '.github/dependabot.yml',
                     '.claude/settings.json', '.claude/settings.local.json', *(f'.claude/{folder}/a' for folder in folders)]:
            with self.subTest(path):
                self.assertTrue(asks(PROJECT, 'Edit', path.replace('**', 'file')))

    def test_ordinary_files_are_not_asked_about(self):
        # Claude Code keeps its worktrees in .claude/worktrees/: a rule for all of .claude would ask at every edit there.
        for path in ('.claude', '.claude/worktrees/a-task/src/page.ts', 'src/page.ts', 'README.md', 'RULEBOOK.md'):
            with self.subTest(path):
                self.assertFalse(asks(PROJECT, 'Edit', path))

    def test_the_global_file_asks_about_a_push_and_not_about_other_git_commands(self):
        both = {'git push': True, 'git push origin main': True, 'git -C . push': True, 'git --no-pager push -f': True,
                'git subtree push -P a origin b': True, 'git status': False, 'git stash push -m x': False,
                'git commit -m "push later"': False}
        shell = {"bash -c 'git push'": True, "bash -lc 'git push'": True, "sh -ec 'git push'": True, "eval 'git push'": True,
                 "bash -c 'git status'": False}
        for tool, commands in (('Bash', {**both, **shell}), ('PowerShell', both)):
            for command, expected in commands.items():
                with self.subTest(tool=tool, command=command):
                    self.assertEqual(asks(GLOBAL, tool, command), expected)


if __name__ == '__main__':
    unittest.main()
