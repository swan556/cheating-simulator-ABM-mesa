# Project brief

Status: specification approved by design interview; pending implementation plan approval.

- **Goal:** Build a reproducible, headless Mesa `3.5.4` agent-based simulation of romantic infidelity and relationship stability in a small town (~100 agents, homes, 4 workplaces, and shared shops/markets) to study how **spatial proximity/separation** interacts with **friend-group social contagion** (via confided/discovered cheating) to shape cheating incidence, discovery cascades, and partnership breakups.
- **Users / expected output:** Simulation modelers and researchers running controlled, multi-seed headless experiments (`mesa.batch_run` with explicit `rng` seeds). Expected outputs are tidy CSV/JSON time-series and run-summary datasets exported from `DataCollector` metrics, plus a CLI/script entry point for running configured ablation sweeps.
- **Non-goals:**
  - Making empirical claims about real-world human psychology, demographics, gender/sexuality asymmetries, or divorce law.
  - Real-time interactive `SolaraViz` browser UI in v1 (deferred to a potential later phase; core `Model` remains compatible via keyword-only `__init__` and pure separation from UI).
  - City-scale road routing, LLM-based agent reasoning, or dynamic friendship rewiring in v1.
- **Acceptance criteria:**
  1. **Environment & quality gate:** `uv.lock` exists, `uv run --locked python scripts/mesa_api.py` verifies `Mesa 3.5.4`, and `uv run --locked python scripts/check.py` passes (`ruff check`, `ruff format --check`, `pyright`, and `pytest` with branch coverage and zero Mesa `DeprecationWarning`/`FutureWarning`).
  2. **Reproducibility:** Identical `rng` seeds produce bit-for-bit identical trajectories, event counts, and `DataCollector` tables across independent runs.
  3. **Structural & mathematical invariants:** Reciprocal monogamy (`a.partner is b <=> b.partner is a`, no self-pairing), undirected static friend cliques excluding partner from peer-norm denominators, bounded probabilities in `(0, 1)`, single-interaction-per-tick lock, and safe zero-denominator handling hold across property-based (`hypothesis`) and scenario tests.
  4. **Controlled dynamics:** Deterministic unit/scenario tests verify scheduled movement (Home/Work/Shop), toroidal wrapping, partner chaperone suppression, next-tick peer-norm propagation from confided/discovered cheating, discovery via witness/leak/mutual-friend gossip, breakup + re-pairing cooldown, and measurable separation between ablation controls (`beta_sep=0`, `beta_peer=0`, and combined conditions) in multi-seed sweeps.
- **Constraints:**
  - Python `>=3.12,<3.15` (baseline `3.12`), `mesa==3.5.4` (`pyproject.toml` + `uv.lock`).
  - Simulation logic stays strictly decoupled from experiment runners and any future UI; all model parameters are keyword-only on `Model.__init__`.
  - All behavioral rules are explicitly documented as **modeling hypotheses**, not empirical behavioral claims.

Architecture baseline: Mesa model owns lifecycle and randomness; domain decisions remain testable; visualization and experiments are separated when introduced.
