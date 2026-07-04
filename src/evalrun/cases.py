from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path


class CaseError(ValueError):
    '''Raised when a cases file cannot be loaded.'''


@dataclass(frozen=True)
class Case:
    '''One prompt evaluation case.'''

    case_id: str
    prompt: str
    expected: str
    stub: str


def _required(name: str, section: configparser.SectionProxy, key: str) -> str:
    if key not in section:
        raise CaseError(f'section [{name}] is missing {key!r}')
    return section[key]


def load_cases(path: Path) -> list[Case]:
    '''Load ordered cases from an INI file.'''
    if not path.is_file():
        raise CaseError(f'cases file not found: {path}')
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with path.open('r', encoding='utf-8') as handle:
            parser.read_file(handle)
    except configparser.Error as exc:
        raise CaseError(f'invalid cases file: {exc}') from exc
    cases: list[Case] = []
    for name in parser.sections():
        section = parser[name]
        prompt = _required(name, section, 'prompt').strip()
        expected = _required(name, section, 'expected').strip('\n')
        stub = _required(name, section, 'stub').strip('\n')
        if not prompt:
            raise CaseError(f'section [{name}] has an empty prompt')
        cases.append(Case(name, prompt, expected, stub))
    if not cases:
        raise CaseError('cases file contains no sections')
    return cases
