# evalrun-cases

A local prompt evaluation runner for small prompt suites. It loads prompt cases from an INI file and scores deterministic stub output with exact matching.

```sh
PYTHONPATH=src python -m evalrun.cli cases.ini --scorer exact
```
