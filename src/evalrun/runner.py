from __future__ import annotations

from dataclasses import dataclass

from .cases import Case


@dataclass(frozen=True)
class Score:
    '''Result for one evaluated case.'''

    case_id: str
    passed: bool
    expected: str
    actual: str


class LocalStub:
    '''Deterministic stub that returns each case canned response.'''

    def complete(self, case: Case) -> str:
        return case.stub


class ExactScorer:
    '''Exact-match scorer for stub output.'''

    name = 'exact'

    def score(self, actual: str, expected: str) -> bool:
        return actual == expected


def run_cases(
    cases: list[Case],
    scorer: ExactScorer | None = None,
    stub: LocalStub | None = None,
) -> list[Score]:
    '''Run cases through the stub and score each output.'''
    active_scorer = scorer or ExactScorer()
    active_stub = stub or LocalStub()
    results: list[Score] = []
    for case in cases:
        actual = active_stub.complete(case)
        passed = active_scorer.score(actual, case.expected)
        results.append(Score(case.case_id, passed, case.expected, actual))
    return results


def summarize(results: list[Score]) -> dict[str, int]:
    '''Return total, passed, and failed counts.'''
    total = len(results)
    passed = sum(1 for result in results if result.passed)
    return {'total': total, 'passed': passed, 'failed': total - passed}
