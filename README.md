# Paired Tail Ledger

Analyze paired scientific measurement differences using an exact finite sign-randomization ensemble, issue observation certificates and inspect the family of currently active reports.

Run an experiment log using Python 3.11 from the project root.

```bash
python -m tailledger < sample_data/experiment.jsonl
python -m unittest discover -s tests -v
```

With a locally prepared `python:3.11-slim` image, the same entry point is available offline using Compose.

```bash
docker compose build
docker compose run --rm -T ledger < sample_data/experiment.jsonl
```

Send one JSON object per line and read one response. The command appends a newline and flushes each response, so it also accepts a continuing request stream. Use [the operation reference](docs/INTERFACE.md) and [the data specification](docs/SPEC.md).
