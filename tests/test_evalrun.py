from __future__ import annotations

import contextlib
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from evalrun.cases import Case, CaseError, load_cases
from evalrun.cli import main
from evalrun.runner import ExactScorer, run_cases, summarize

CASES = '''[ssh-agent]
prompt = Explain ssh-agent forwarding.
expected = Forwarding reuses loaded keys.
stub = Forwarding reuses loaded keys.

[ssh-config]
prompt = Parse Host blocks.
expected = Host blocks parsed.
stub = Host blocks skipped.
'''


class CaseLoadingTest(unittest.TestCase):
    def test_loads_ordered_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.ini'
            path.write_text(CASES, encoding='utf-8')
            cases = load_cases(path)
        self.assertEqual([case.case_id for case in cases], ['ssh-agent', 'ssh-config'])
        self.assertEqual(cases[0].prompt, 'Explain ssh-agent forwarding.')

    def test_rejects_missing_file(self):
        with self.assertRaises(CaseError):
            load_cases(Path('does-not-exist.ini'))

    def test_rejects_missing_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.ini'
            path.write_text('[broken]\nprompt = only prompt\n', encoding='utf-8')
            with self.assertRaises(CaseError):
                load_cases(path)

    def test_rejects_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'empty.ini'
            path.write_text('', encoding='utf-8')
            with self.assertRaises(CaseError):
                load_cases(path)

    def test_rejects_blank_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'blank.ini'
            path.write_text('[blank]\nprompt =   \nexpected = value\nstub = value\n', encoding='utf-8')
            with self.assertRaises(CaseError):
                load_cases(path)


class ScoringTest(unittest.TestCase):
    def test_exact_match(self):
        scorer = ExactScorer()
        self.assertTrue(scorer.score('same', 'same'))
        self.assertFalse(scorer.score('same ', 'same'))

    def test_run_cases_summary(self):
        cases = [
            Case('a', 'prompt', 'yes', 'yes'),
            Case('b', 'prompt', 'yes', 'no'),
        ]
        results = run_cases(cases)
        self.assertEqual(summarize(results), {'total': 2, 'passed': 1, 'failed': 1})


class CliTest(unittest.TestCase):
    def test_json_output_and_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_path = tmp_path / 'cases.ini'
            cases_path.write_text(CASES, encoding='utf-8')
            db_path = tmp_path / 'runs.sqlite'
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(cases_path), '--json', '--db', str(db_path)])
            payload = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual(payload['summary']['total'], 2)
            self.assertEqual(payload['summary']['passed'], 1)
            with sqlite3.connect(db_path) as conn:
                runs = conn.execute('SELECT COUNT(*) FROM runs').fetchone()[0]
                results = conn.execute('SELECT COUNT(*) FROM results').fetchone()[0]
            self.assertEqual(runs, 1)
            self.assertEqual(results, 2)

    def test_bad_cases_file_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main([str(Path(tmp) / 'missing.ini')])
            self.assertEqual(code, 2)
            self.assertIn('cases file not found', err.getvalue())


if __name__ == '__main__':
    unittest.main()
