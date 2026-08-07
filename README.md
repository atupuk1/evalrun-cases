# evalrun-cases

A local prompt evaluation runner for small prompt suites. It reads cases from an INI file,
passes each prompt to a deterministic stub, and scores the stub output with an exact-match scorer.

Cases define `prompt`, `expected`, and `stub` values; the stub value is the canned local response. Results are printed as a table and stored in SQLite when `--db` is supplied.

```sh
PYTHONPATH=src python -m evalrun.cli cases.ini --scorer exact
```
