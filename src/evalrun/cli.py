from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import asdict
from pathlib import Path

from .cases import CaseError, load_cases
from .runner import ExactScorer, LocalStub, Score, run_cases, summarize

SCHEMA = '''
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    scorer TEXT NOT NULL,
    total INTEGER NOT NULL,
    passed INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    case_id TEXT NOT NULL,
    passed INTEGER NOT NULL,
    expected TEXT NOT NULL,
    actual TEXT NOT NULL
);
'''


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='evalrun',
        description='Run local prompt cases with exact-match scoring.',
    )
    parser.add_argument('cases', type=Path, help='INI file containing prompt cases')
    parser.add_argument('--scorer', choices=['exact'], default='exact', help='scoring strategy')
    parser.add_argument('--db', type=Path, help='optional SQLite file for run history')
    parser.add_argument('--json', action='store_true', help='print results as JSON')
    return parser


def save_run(db_path: Path, scorer: str, results: list[Score]) -> int:
    summary = summarize(results)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        cursor = conn.execute(
            'INSERT INTO runs (scorer, total, passed) VALUES (?, ?, ?)',
            (scorer, summary['total'], summary['passed']),
        )
        run_id = int(cursor.lastrowid)
        conn.executemany(
            'INSERT INTO results (run_id, case_id, passed, expected, actual) VALUES (?, ?, ?, ?, ?)',
            [
                (run_id, result.case_id, int(result.passed), result.expected, result.actual)
                for result in results
            ],
        )
    return run_id


def format_table(results: list[Score]) -> str:
    rows = ['case\tresult\texpected\tactual']
    for result in results:
        status = 'pass' if result.passed else 'fail'
        rows.append(f'{result.case_id}\t{status}\t{result.expected}\t{result.actual}')
    return '\n'.join(rows)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cases = load_cases(args.cases)
    except CaseError as exc:
        print(f'evalrun: {exc}', file=sys.stderr)
        return 2
    scorer = ExactScorer()
    results = run_cases(cases, scorer=scorer, stub=LocalStub())
    summary = summarize(results)
    if args.json:
        payload = {
            'summary': summary,
            'results': [asdict(result) for result in results],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_table(results))
        print(str(summary['passed']) + '/' + str(summary['total']) + ' passed')
    if args.db:
        run_id = save_run(args.db, scorer.name, results)
        if not args.json:
            print(f'stored run {run_id} in {args.db}')
    return 0 if summary['failed'] == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
