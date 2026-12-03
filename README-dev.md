# Developer Guide: AI Sec Project

## Setup

Install [uv](https://docs.astral.sh/uv/) and [just](https://just.systems), then:

```bash
uv sync      # create .venv with the package and the dev tools (pytest, ruff)
just test    # run the tests
just smoke   # build the wheel, install it in a fresh venv, scan tests/fixtures/terraform
```

`just --list` shows the other recipes: `lint`, `build` and `report` (opens the
latest `report.html`).

The Makefile and its Docker targets are gone. The Dockerfile is kept but not
updated yet.
