"""What the documents promise: one version everywhere, a last step that finds every blank, scripts that start as copied."""
import os
import pathlib
import re
import shlex
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / 'template'


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class Docs(unittest.TestCase):
    def test_the_rules_name_the_newest_version_of_both_changelogs(self):
        # A project syncs from the version its RULE.md names; a version that only some of the files know leaves changes out.
        found = {path: re.findall(r'^<!-- Agentrule v(\d{4}\.\d\d\.\d\d(?:\.\d+)?)\b', read(path), re.M)
                 for path in ('template/RULE.md', 'template/RULE.ZH.md')}
        for path, title in (('README.md', 'Changelog'), ('README.ZH.md', '变更记录')):
            # An entry in another form counts as an empty version, which breaks the order.
            versions = re.findall(r'^- (?:\*\*v(\d{4}\.\d\d\.\d\d(?:\.\d+)?)\*\* — )?', read(path).split(f'\n## {title}\n')[1], re.M)
            self.assertEqual(versions, sorted(versions, reverse=True), path)
            self.assertNotIn(versions[0], versions[1:], path)   # a second version on one day is .2, see CLAUDE.md
            found[path] = versions[:1]
        newest = found['README.md']
        self.assertEqual(len(newest), 1)
        self.assertEqual(found, dict.fromkeys(found, newest))

    def test_the_last_adoption_step_finds_every_file_with_a_blank(self):
        blank = re.compile(r'\{\{|\[PROJECT FILL-IN|【项目填写|Template note|模版说明')
        blanks = {str(p.relative_to(TEMPLATE)) for p in TEMPLATE.rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts and blank.search(p.read_text(encoding='utf-8', errors='ignore'))}
        self.assertGreater(len(blanks), 8)
        for readme in ('README.md', 'README.ZH.md'):
            with self.subTest(readme):
                command, = re.findall(r"^ +(grep -rnE '.*)$", read(readme), re.M)
                self.assertEqual(shlex.split(command)[:2], ['grep', '-rnE'])
                lines = subprocess.run(['bash', '-c', command], cwd=TEMPLATE, capture_output=True, text=True, encoding='utf-8').stdout
                self.assertEqual({line.split(':')[0] for line in lines.splitlines()}, blanks)

    def test_the_scripts_start_as_copied(self):
        scripts = [p for p in (TEMPLATE / 'docs/reviews/tools').iterdir() if p.suffix in ('.sh', '.py')]
        self.assertGreater(len(scripts), 5)
        for script in scripts:
            with self.subTest(script.name):
                self.assertTrue(os.access(script, os.X_OK))
                self.assertTrue(script.read_bytes().startswith(b'#!/'))


if __name__ == '__main__':
    unittest.main()
