# API grounding and source selection

Use the installed release as the contract. The package pin is Mesa 3.5.4 (published 2026-11-26). Do not confuse stable releases with Mesa 4 prereleases. Re-check when updating dependencies, not on every run.

## Sources in order of relevance
- Installed version and source: `uv run --locked python scripts/mesa_api.py` and `uv run --locked python scripts/mesa_api.py --symbol mesa.Model --source`.
- Exact release source: https://github.com/mesa/mesa/releases and https://github.com/mesa/mesa/tree/v3.5.4 (verify tag exists; otherwise use release-linked source).
- Package metadata: https://pypi.org/project/Mesa/3.5.4/ .
- Documentation: https://mesa.readthedocs.io/stable/ ; use the version selector if an exact release is available. Do not assume `/stable/` is frozen. If docs lack an exact version, verify against installed source and release tests.
- Migration guide: https://mesa.readthedocs.io/stable/migration_guide.html . Treat historical guidance as historical.
- Examples: https://github.com/mesa/mesa-examples ; verify each against installed release.
- Antigravity conventions: https://antigravity.google/docs/rules-workflows/ and https://antigravity.google/docs/skills/ .

## Optional Context7 MCP
Read https://context7.com/docs/resources/all-clients and https://context7.com/docs/clients/cli for current setup. If Node/npm is installed, `npx -y @upstash/context7 setup` launches the setup wizard; select MCP and Antigravity if offered. Review all proposed configuration changes and use the current official manual instructions if the wizard lacks the target. Never commit API keys. Context7 indexing coverage for Mesa is unverified; it is not a substitute for official docs and local source. No MCP server is required to use the pack.

## Evidence record for new APIs
For nontrivial new framework calls, include in the task report or durable design record:
- Version; module and symbol; signature; exact source URL/path; behavior and lifecycle assumptions.
- Minimal runtime probe/test; result; warning or incompatibility if any.
- Native alternative considered and reason for any custom implementation.

If external access fails, use local inspection and tests; if the dependency is not installed, report the limitation and don't claim API verification.
