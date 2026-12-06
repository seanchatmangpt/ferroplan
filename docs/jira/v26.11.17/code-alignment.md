# code-alignment — ferroplan v26.11.17

Standing: PASS

## Identity
- Path: `/Users/sac/ferroplan`
- Branch at generation: main
- HEAD: 10b7da1bb5f5394484a204f3decffa604d4c35a3
- Tracked files: 2199
- Tracked docs markdown: 153

## Build manifests (tracked at the commit above)
- `Cargo.toml`
- `justfile`
- `ggen.toml`
- `CLAUDE.md`
- `README.md`

## Top-level layout (tracked file counts)
- `.`: 24
- `.autonomic`: 1
- `.chatmangpt`: 1
- `.claude`: 15
- `.claude-plugin`: 1
- `.devcontainer`: 3
- `.ggen-v2`: 2
- `.github`: 10
- `.sa2a`: 1
- `.sjira`: 2
- `assets`: 11
- `benchmarks`: 649
- `book`: 28
- `crates`: 801
- `crucible`: 109
- `deploy`: 1
- `docs`: 155
- `domains`: 4
- `examples`: 155
- `ontology`: 14
- `plugins`: 162
- `receipts`: 17
- `scripts`: 22
- `tests`: 1
- `vendor`: 10

## Prior doc waves
- `docs/jira/v26.9.17`
- `docs/jira/v26.9.19`
- `docs/jira/v26.11.16`

## Falsifiers
- Any tracked path above absent at HEAD, or a count differing from `git ls-files`.
- HEAD sha not equal to or an ancestor of the live HEAD.

## Acceptance
```bash
python3 ~/zcode-cli/scripts/docs_v261117.py validate /Users/sac/ferroplan
```
Expected: exit 0 and `PASS`.

## See Also
- `~/zcode-cli/scripts/docs_v261117.py`
