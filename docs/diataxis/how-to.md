# How-to Guides

Task-focused recipes for applying `ferroplan`'s capabilities to specific problems.

---

## Plan Classical, ADL, Numeric, and Derived Domains

### Run multi-core parallel rungs (`--threads N`)

When `threads >= 2` (and `FF_PARALLEL_RUNGS` is not `0`), `ferroplan` runs the search ladder's rungs concurrently, each receiving the full wall budget; the first plan found cancels the remaining workers:

```sh
ff -o domain.pddl -f problem.pddl --threads 4
```

To keep the single-threaded deterministic sequential ladder while still parallelizing grounding and heuristic evaluation, set:

```sh
FF_PARALLEL_RUNGS=0 ff -o domain.pddl -f problem.pddl --threads 4
```

### Force a specific search strategy or disable helpful actions

```sh
ff -o domain.pddl -f problem.pddl --search best-first --no-helpful
ff -o domain.pddl -f problem.pddl --search ehc --weight-g 1.0 --weight-h 5.0
```

### Enable experimental red-black guidance or partition rung

Both features from the `0.30`/`0.31` cycles remain opt-in:

```sh
FF_RB=1 ff -o domain.pddl -f problem.pddl
FF_PARTITION_RUNG=1 ff -o domain.pddl -f problem.pddl
```

---

## Prove Optimality, Run Symbolic BDD, or Run Bounded SAT

### Compute a certified cost-optimal plan (`Mode::Optimal`)

`Mode::Optimal` runs symbolic bidirectional BDD search (`0.32 Lane V.2`, `symbolic` + `bdd` + `vars`) ahead of A* + incremental LM-cut (with $h^{\max}$ fallback via `FF_NO_LMCUT=1`) and never guesses under `auto`:

```sh
ff -o domain.pddl -f problem.pddl --mode optimal --json
```

To bypass the `0.32` symbolic BDD search and run A* + LM-cut directly (the `0.31` route):

```sh
FF_OPT_LANE_V=0 ff -o domain.pddl -f problem.pddl --mode optimal
```

### Opt into iPDB pattern databases under saturated cost partitioning

```sh
FF_OPT_PDB=ipdb ff -o domain.pddl -f problem.pddl --mode optimal
```

### Use the bounded-horizon CDCL SAT compiler (`Mode::Sat`)

`Mode::Sat` compiles pure-STRIPS tasks via $\exists$-step CNF (`ferroplan-sat`) and temporal tasks via snap events + STN-taught CEGAR, declining unsupported features (numeric, conditional effects, TILs, trajectory constraints) with a named note rather than returning a false "unsolvable":

```sh
ff -o domain.pddl -f problem.pddl --mode sat --json
```

To opt classical `auto` mode into trying SAT first with automatic fallback:

```sh
FF_SAT_CLASSICAL=1 ff -o domain.pddl -f problem.pddl
```

---

## Optimize PDDL3 Preferences and Trajectory Constraints

### Optimize soft goals and trajectory preferences

`Mode::Auto` automatically routes preference/metric tasks to `Mode::Pddl3`, running incumbent-zero hard-goal seeding, one-grounding polish, closed-form subset `selection`, and ESPC / anytime branch-and-bound:

```sh
ff -o domain.pddl -f problem.pddl --mode pddl3 --json
```

To return the first plan that satisfies hard goals without optimizing soft preferences:

```sh
ff -o domain.pddl -f problem.pddl --satisfice
```

### Tune preference polish, RWA*, and constraint compilation

- Enable restarting weighted A* schedule (`5, 3, 2, 1.5, 1` by default, or custom comma-separated weights):

  ```sh
  FF_PREF_RWA=1 ff -o domain.pddl -f problem.pddl --mode pddl3
  ```

- Compile hard trajectory constraints into goal conditions instead of a forced-terminal `TRAJ-END` action:

  ```sh
  FF_NO_TRAJ_END=1 ff -o domain.pddl -f problem.pddl
  ```

- Reject all `(:constraints ...)` blocks immediately (pre-0.7 strict mode):

  ```sh
  FF_CONSTRAINTS_REJECT=1 ff -o domain.pddl -f problem.pddl
  ```

---

## Plan Temporal Durative Domains and Decompose Large Goals

### Solve PDDL2.1 temporal domains (`Mode::Temporal`)

```sh
ff -o domain.pddl -f problem.pddl --mode temporal --ipc
```

`Mode::Temporal` supports durative actions, constant/parameter/state-dependent durations, duration inequalities, timed initial literals (`(at <t> <lit>)`), `over all` invariants, `within` / `always-within` constraints, object-symmetry orbits, concurrent actor repacking (`tsched`), and classical compression (`tcompress`, disabled via `FF_NO_TCOMPRESS=1`).

### Enable temporal demand and concurrency knobs

```sh
FF_TDEMAND=1 FF_TCONC=1 ff -o examples/cabin/domain.pddl -f examples/cabin/forge-2smith.pddl --mode temporal
```

### Decompose a large temporal goal into ordered contracts

When a multi-part temporal goal exceeds one-shot search, use `--decompose` (or `ferroplan::decompose`, `tresolve`, or MCP `decompose`):

```sh
ff -o domain.pddl -f problem.pddl --decompose --json
```

Each returned `Contract` carries its sub-goal, zero-based sub-plan, makespan, and timeline `offset`, alongside the stitched whole-goal `Plan` (or `monolithic: true` if no valid split exists).

---

## Synthesize and Validate PPDDL Policies

Use `ferroplan-ppddl` to synthesize an explicit-MDP policy from a PPDDL 1.0 domain + problem, validate it, and run Monte Carlo simulation episodes:

```sh
cargo run -p ferroplan-cli --bin ferroplan-ppddl -- \
  -o examples/daily_agent_methods/domain.ppddl \
  -f examples/daily_agent_methods/problem-2026-07-31.ppddl \
  --objective maximize-goal-probability \
  --episodes 1000 \
  --seed 42
```

In Rust, call `solve_ppddl`, `validate_ppddl_policy`, and `simulate_ppddl` (or `solve_ppddl_production` for bounded production limits).

---

## Solve HDDL Tasks and Validate FOND Policies

### Validate HDDL files before solving

```sh
cargo run -p ferroplan-hddl --example validate_files -- domain.hddl problem.hddl
```

### Run the Eve -> HDDL bridge (`solve_hddl_from_eve`)

1. Call `Eve::enter(EveRequest { ... })` to project human purpose onto `EveHandoff` (containing `hddl`, optional `ppddl`, `ggen`, `mcp_plus`, `truex`).
2. Pass `&handoff` and `&PlannerLimits` to `ferroplan::hddl::solve_hddl_from_eve(&handoff, &limits)`:
   - If the problem text omits `:htn`, Eve's `root_task` is spliced before the closing parenthesis (comment-aware).
   - If the problem text declares an `:htn` network that differs from Eve's `root_task`, the bridge refuses with `HddlError::RootTaskMismatch`.

### Validate a FOND policy independently (`fond_policy_validate` / `fond_validate`)

- **Rust**: `ferroplan::validate_fond_policy(&planning_problem, &universal_plan)` returns a `PolicyValidationReport` (`PolicyGuarantee::Strong`, `PolicyGuarantee::StrongCyclic`, or `PolicyGuarantee::Invalid`) plus sorted `issues`.
- **WASI ABI**: Invoke `{"op": "fond_policy_validate", "problem": ..., "plan": ...}` or `{"op": "fond_validate", "problem": ..., "plan": ...}`. Note that `fond_policy` responses also embed the validation report automatically.

---

## Repair Plans, Fork Minds, and Probe Counterfactuals

### Use DfCM construct-only session repair over WASI or browser WASM

In `ferroplan-wasm` (browser `WasmSession::repair` and WASI `"session_repair"`):

1. Open or fork a session (`session_new` / `session_fork` with optional `keep_plan`).
2. Apply world updates (`session_observe`, `session_set_fact`, `session_set_fluent`, `session_set_goal`, or temporal `session_apply_start` / `session_elapse`).
3. Call `session_repair` with `{evals, mem_mb}`:
   - If the remaining suffix from `cursor` (`suffix_json` / `step_json` / `plan_valid_json`) is still valid, it reuses it with **zero search**.
   - Otherwise it runs `replan_following` (`session_replan_following`) to preserve any still-applicable prefix.
   - If no prior plan exists, it falls back to a bounded `replan`.

### Probe candidate actions or observations without mutating the parent

Call `session_probe` (or `WasmSession::probe_json`) with a list of candidate adjustments. Each candidate runs on a cheap `Session::fork()`, leaving the parent session's state, plan, and cursor untouched.

---

## Validate, Trace, Introspect, and Check Reachability

- **Validate any plan**: `ff -o domain.pddl -f problem.pddl --validate plan.soln` (or MCP `validate`, or `ferroplan::verify::verify`).
- **Trace step-by-step state snapshots**: call `ferroplan::trace(&domain_src, &problem_src, &steps)` (or `trace_production`) to inspect per-step `StateSnapshot`s.
- **Introspect causal links and invariant spans**: use `ferroplan::introspect` to trace last-achiever causal links on classical plans and `over all` invariant spans on temporal plans.
- **Compute bounded backward safety reachability**: construct `ferroplan::reachability::BackwardSafeSet::from_successors(&successors, &prohibited, max_depth)` (or `from_predecessors`) and query `is_safe(state)`, `unsafe_count()`, `depth_reached()`, and `saturated()`.
- **Extract view-agnostic graph projections**: use `ferroplan::viz` to extract typed object nodes and static predicate edges for Bevy or web UIs.
- **Explain a failure or refusal**: call `ferroplan::explain_production(...)`, WASI `"explain"`, or MCP `doctor_explain`.

---

## Run MCP, WASM, Python, Bevy, Runtime, and Crucible

### Run MCP / MCP+ servers

- Full 42-tool stdio server: `cargo run -p ferroplan-mcp --bin ferroplan-mcp`
- Readiness-gated MCP+ server: `cargo run -p ferroplan-mcp --bin ferroplan-mcp-plus`

### Build and test WASM / WASI

- Browser bundle (`wasm32-unknown-unknown`): `sh crates/ferroplan-wasm/build.sh`
- WASI `wasm32-wasip1` build & ontology pin check: `just wasm-build-pin`
- Regenerate & verify `ggen` host/registry projections: `just ggen-version-check && just wasm-gen-check`
- Node browser-surface tests (`wasm-pack`): `just wasm-test`

### Build Python wheels (`crates/ferroplan-py`)

```sh
cd crates/ferroplan-py && maturin build --release
```

### Launch the Bevy GUI (`ferroplan-bevy`)

```sh
cargo run -p ferroplan-bevy -- domain.pddl problem.pddl
```

### Use `ferroplan-runtime` as a multi-plan control plane

`crates/ferroplan-runtime` provides standalone control-plane primitives (circuit breakers, leases, WIP-bounded schedulers, backoff, context/epochs, telemetry, OCEL/POWL/TLA/trim-tab evidence, and replay) decoupled from the planner core.

### Run Crucible benchmark sweeps

`crucible/` (`crucible`, `crucible-core`, `crucible-publish`) is an independent workspace (`exclude = ["crates/ferroplan-py", "crucible"]`). Run board or subset sweeps via:

```sh
cargo run --manifest-path crucible/Cargo.toml -- sweep --board <board> --rows <range>
```

---

## Bound Memory, Wall-Clock Budgets, and Invariant Synthesis

- **Per-call wall & cancellation (Rust library)**: set `Options { wall_ms: Some(ms), should_continue: Some(arc_bool), .. }` for `solve`, or `PlannerLimits { max_wall_ms, .. }` for `solve_hddl`.
- **Process wall-clock limit**: set `FF_TIME_LIMIT=<seconds>` (checked across grounding, search rungs, and temporal search).
- **Resident memory ceiling**: set `FF_MEM_BUDGET_GB=<gb>` (work on an already-held plan stops at 75% via `FF_MEM_TRIP_FRAC`).
- **Production envelope (`ff --production`)**: caps input sizes (`--max-domain-bytes`, `--max-problem-bytes`), search (`--max-evaluated`), outputs (`--max-plan-steps`, `--max-output-bytes`), and workers (`--max-workers`), emitting stable exit codes (`0` solved, `2` parse/model/request refusal, `3` no plan, `4` unsupported, `5` limit exceeded).
- **Invariant cover fixes (opt-in from `0.32`)**: enable `FF_INV=all` (plus `FF_INV_TRIM=1` in `vars`) or individual flags (`FF_INV_ZERO_SEED=1`, `FF_INV_PER_INSTANCE=1`, `FF_INV_NEG_TWIN=1`) to expand synthesized mutex groups.
