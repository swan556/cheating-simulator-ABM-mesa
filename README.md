# Mesa + Antigravity engineering starter

An agent-ready Python project scaffold, not a completed simulation. Designed for smaller models using short mandatory rules, task-specific skills, local API evidence, and executable feedback. Verified against official customization documentation on 2026-12-07. Mesa is pinned to 3.5.4 (stable release); Python 3.12 is the baseline.

## Get started (Arch Linux / zsh)

Install `uv` if not already installed: `sudo pacman -S uv`. Then from this directory:

```sh
uv python install 3.12
uv lock
uv sync --locked
uv run --locked python scripts/mesa_api.py
uv run --locked python scripts/check.py
git init
uv run --locked pre-commit install
agy
```

Use an existing repository instead of `git init` if applicable. Commit the generated `uv.lock` with the project. Never run `uv lock` automatically for unrelated tasks. CI requires the lockfile. This archive deliberately omits `uv.lock`: package resolution was unavailable in the creation environment. The scaffold was statically checked, but the dependency-backed checks must be run locally before treating it as verified.

Open this directory as the Antigravity workspace, not its parent. Hidden `.agents/` must be retained. Check customization discovery in the app/CLI; if a skill is not automatically discovered, explicitly ask the agent to read its SKILL.md. See [official rules](https://antigravity.google/docs/rules-workflows/) and [skills](https://antigravity.google/docs/skills/).

Optional documentation MCP: follow `docs/API_SOURCES.md`. No global configuration is overwritten by this pack.

## First task for the agent

Paste `docs/START_PROMPT.md` into AGY, then edit `docs/PROJECT.md` and `docs/MODEL_SPEC.md` with your requirements. The neutral random-walk example is disposable; preserve its purpose as a smoke test or replace it with meaningful tests of the actual simulation. Do not treat it as the social simulation design.

## Contents

- `AGENTS.md`: always-on operating contract, routing and completion requirements.
- `.agents/rules/`: Python, Mesa, scientific integrity and verification constraints.
- `.agents/skills/`: eight focused workflows (Mesa, implementation, simulation design/testing, review, debugging, profiling and dependency maintenance).
- `docs/`: project/spec templates, API evidence sources, initial prompt, work log.
- `scripts/`: local API inspection and canonical quality gate.
- `src/`, `tests/`: minimal random-walk example and seeded/property-based tests.
- `pyproject.toml`, `.pre-commit-config.yaml`, `.github/workflows/quality.yml`: dependency and quality configuration.

Rules are not a guarantee of quality or automatic agent compliance. The tests, CI, version evidence and human review are the enforcement layer. Configure required CI status checks on your GitHub branch if you want merges blocked on failure.
