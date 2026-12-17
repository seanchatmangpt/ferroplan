# Reference

Factual specification of every crate, module, capability contract, API surface, CLI flag, WASI operation, `wasm-bindgen` export, MCP tool, environment knob, and research lineage in `ferroplan` (`v0.31.0`).

---

## Workspace Crates

| Crate | Path | Role | Key Dependencies / Constraints |
| :--- | :--- | :--- | :--- |
| `ferroplan` | `crates/ferroplan` | Core PDDL/PPDDL/FOND/HDDL planner library, `Session`, `Eve`, `readiness`, `production` | Depends on `ferroplan-sat`, `ferroplan-hddl`; optional `schema` feature (`schemars`) |
| `ferroplan-cli` | `crates/ferroplan-cli` | Binaries: `ff`, `ferroplan-harvest`, `ferroplan-ppddl` | `clap`, `anyhow`, `blake3` |
| `ferroplan-sat` | `crates/ferroplan-sat` | In-tree CDCL SAT solver (absorbed from `varisat 0.2.2`) | Zero external dependencies (including dev) |
| `ferroplan-hddl` | `crates/ferroplan-hddl` | Typed HDDL + `oneof` / `:probabilistic` parser, validator, grounder, FOND translator | Zero external dependencies; `#![forbid(unsafe_code)]` |
| `ferroplan-runtime` | `crates/ferroplan-runtime` | Multi-plan provider-switching control plane (`43` modules) | `publish = false` |
| `ferroplan-wasm` | `crates/ferroplan-wasm` | Browser `wasm-bindgen` bindings + `wasm32-wasip1` JSON ABI (`wasi_abi.rs`) + offline browser demo (`web/`) + `ggen` Beam host templates | Dual target: browser (`wasm-bindgen`) and WASI (`wasi_abi.rs`) |
| `ferroplan-mcp` | `crates/ferroplan-mcp` | Binaries: `ferroplan-mcp` (42-tool stdio MCP) and `ferroplan-mcp-plus` (readiness-gated MCP+) | `rust-version = "1.88"`, `rmcp 3.1`, `bcinr-cmca`, `tokio` |
| `ferroplan-bevy` | `crates/ferroplan-bevy` | Bevy 0.19 interactive graph visualizer, plan animator, and Blockly-style domain/problem editor | `publish = false` |
| `ferroplan-py` | `crates/ferroplan-py` | Standalone PyO3 `abi3-py38` Python wheel (`maturin`); excluded from workspace root | `pyo3 = "0.29"` |
| `crucible` workspace | `crucible/` | Standalone benchmark sweep referee (`crucible`, `crucible-core`, `crucible-publish`); excluded from workspace root | Own `Cargo.toml` |

---

## Core Crate Modules (`crates/ferroplan/src/lib.rs`)

All **62** public modules exported by `ferroplan`:

| Category | Modules |
| :--- | :--- |
| **Data-oriented engine** (32) | `bdd` (in-house BDD engine), `bitset` (dense fact bitsets), `clock` (monotonic timers), `derived` (static `:derived` axiom closure), `features` (task feature extraction), `ground` (MCV-join + flat-template grounder), `hash` (deterministic `FxHash`), `hddl` (HDDL -> FOND + Eve bridge), `heuristic` (`h^FF`, consumption charge, `Hatches`), `introspect` (causal links & invariant spans), `invariants` (lifted mutex synthesis), `ladder` (wall-sliced rung ladder), `lama` (LAMA / novelty-first LAMA), `landmarks` (fact landmark graph), `lexer` (Metric-FF-compatible PDDL tokenizer), `mem` (RSS tracking & memory latch), `novelty` (width/novelty & `BFWS`), `optimal` (A* + incremental LM-cut), `orbits` (object-symmetry orbits), `output` (IPC & text formatting), `packed` (`PackedTask`, `Csr`, `Achievers`), `par` (parallel helpers), `parallel` (multi-rung & batch parallelism), `parser` (PDDL/PPDDL parser), `pdb` (pattern databases & SCP), `reachability` (`BackwardSafeSet`), `redblack` (red-black relaxed plans), `resource` (one-hot count chains), `search` (EHC, weighted best-first, `CallBudget`), `symbolic` (bidirectional BDD uniform-cost search), `types` (AST & IR types), `vars` (`SAS+` disjoint variable cover) |
| **Planning modes & runtime** (25) | `constraints` (PDDL3 trajectory monitors & `simplify_static`), `costs` (`:action-costs` metric fluent), `espc` (ESPC preference penalty loop), `operator_compiler` (typed operator compilation), `partition` (subgoal partitioning), `pddl3` (goal preferences, polish, RWA*), `plan` (plan structures), `planning_runtime` (`solve_planning_type`, strong & strong-cyclic FOND), `planning_types` (universal 18-type taxonomy & router), `policy_validation` (`validate_fond_policy`), `portfolio` (sequential portfolio), `ppddl` (explicit-MDP PPDDL 1.0), `production` (bounded production wrappers), `production_explain` (bounded explain/decompose), `report` (run reports), `resolve` (partition-and-resolve stitcher), `sat` ($\exists$-step & STN-CEGAR SAT encoder), `selection` (closed-form preference-subset solver), `tcompress` (classical compression for temporal tasks), `temporal` (decision-epoch temporal search), `trace` (stepwise `StateSnapshot` replay), `tresolve` (temporal goal decomposition), `tsched` (concurrent actor repacking), `verify` (independent plan verifier), `viz` (view-agnostic graph projection) |
| **Public API & orchestration** (5) | `api` (`parse`, `solve`, `decompose`, `Options`, `Mode`, `Search`), `eve` (`Eve::enter`, `EveHandoff`), `planner` (`run_ff`, `run_planner`), `readiness` (`capability_manifest`, `evaluate_readiness`, `solve_production`), `session` (`Session`, `ThinkBudget`, `ThinkVerdict`, `Think`) |

---

## Sub-Crates and Harness Modules

- **`ferroplan-hddl`** (`6` modules, `#![forbid(unsafe_code)]`): `ast`, `grounder`, `parser`, `probabilistic` (`:probabilistic` -> `oneof` + weights), `translate` (ground IR -> explicit FOND `PlanningProblem`), `validate` (types, arities, ordering cycles, `oneof` placement, reachability warnings).
- **`ferroplan-sat`** (`4` public modules): `cnf` (`CnfFormula`, `ExtendFormula`), `dimacs`, `lit` (`Lit`, `Var`), `solver` (`Solver`, `SolverError`).
- **`ferroplan-runtime`** (`43` modules): `authority`, `backoff`, `budget`, `capability`, `circuit`, `context`, `coordinator`, `deadline`, `dispatcher`, `edge`, `epoch`, `evidence`, `exact_subject`, `failure`, `fond`, `graph`, `hddl`, `health`, `idempotency`, `lease`, `observation`, `ocel`, `outcome`, `plan`, `policy`, `poly_evidence`, `portfolio`, `powl`, `provider`, `ptd`, `receipt`, `reconcile`, `recovery`, `registry`, `replay`, `runtime`, `scheduler`, `state`, `supervision`, `switch`, `telemetry`, `tla_evidence`, `trimtab`.
- **`crucible` workspace** (`3` crates): `crucible` (CLI & sweep orchestration), `crucible-core` (SQLite schema, execution supervision, referee, process RSS monitor), `crucible-publish` (scoreboard & archive renderer).

---

## Canonical `capability_manifest()` Inventory

`ferroplan::capability_manifest()` emits `CAPABILITY_MANIFEST_SCHEMA` with 21 sorted `CapabilityContract` entries (all `shipped: true`):

| Capability ID | Component | Interface | Authority | Determinism | Replay |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `fp.bevy` | `crates/ferroplan-bevy` | `BevyGui` | `PresentationOnly` | `OutcomeEquivalent` | `Outcome` |
| `fp.cli` | `crates/ferroplan-cli` | `NativeCli` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.decompose` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.explain` | `crates/ferroplan` | `RustLibrary` | `EvidenceOnly` | `Exact` | `Exact` |
| `fp.core.fingerprint` | `crates/ferroplan` | `RustLibrary` | `EvidenceOnly` | `Exact` | `Exact` |
| `fp.core.fond` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.hddl` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.parallel` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.parse` | `crates/ferroplan` | `RustLibrary` | `EvidenceOnly` | `Exact` | `Exact` |
| `fp.core.ppddl` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.session` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `OutcomeEquivalent` | `Outcome` |
| `fp.core.solve` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.core.trace` | `crates/ferroplan` | `RustLibrary` | `EvidenceOnly` | `Exact` | `Exact` |
| `fp.core.validate` | `crates/ferroplan` | `RustLibrary` | `EvidenceOnly` | `Exact` | `Exact` |
| `fp.docs` | `book` | `Documentation` | `PresentationOnly` | `NotApplicable` | `BuildReproducible` |
| `fp.eve.enter` | `crates/ferroplan` | `RustLibrary` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.mcpplus` | `crates/ferroplan-mcp` | `McpPlus` | `CandidateOnly` | `OutcomeEquivalent` | `Outcome` |
| `fp.plugin.chatman` | `plugins/chatman-ecosystem` | `Plugin` | `CandidateOnly` | `OutcomeEquivalent` | `Outcome` |
| `fp.python` | `crates/ferroplan-py` | `PythonAbi3` | `CandidateOnly` | `Exact` | `Exact` |
| `fp.release` | `.github/workflows` | `ReleasePipeline` | `EvidenceOnly` | `NotApplicable` | `BuildReproducible` |
| `fp.wasm` | `crates/ferroplan-wasm` | `BrowserWasm` | `CandidateOnly` | `Exact` | `Exact` |

**Authority notice embedded in every manifest**:
`"Planner outputs are candidate-only; BRCE/POWL/OCEL/Truex receipt closure owns authoritative consequence."`

---

## Rust Library API (`ferroplan`)

### Core Planning & Modes (`api`)

- `parse(src: &str) -> ParseReport` — Syntax-check a PDDL domain or problem without grounding/solving.
- `solve(domain_src: &str, problem_src: &str, opts: &Options) -> Result<Solution, SolveError>`
- `decompose(domain_src: &str, problem_src: &str, opts: &Options) -> Result<Decomposition, SolveError>`

#### Modes and Search Strategies

- **`Mode`**: `Auto`, `Ff`, `Partition`, `Pddl3`, `Temporal`, `Portfolio`, `Optimal`, `Sat`
- **`Search`**: `Auto`, `Ehc`, `BestFirst`, `EhcThenBestFirst`
- **`Options` fields**: `mode`, `search`, `helpful_actions` (`true`), `weight_g` (`1.0`), `weight_h` (`5.0`), `threads` (`0` = auto), `max_evaluated` (`None`), `optimize` (`true`), `wall_ms` (`None`), `should_continue: Option<Arc<AtomicBool>>` (`None`, skipped by serde).

### `Session` and `Think` API (`session`)

- `Session::new(domain_src, problem_src, opts) -> Result<Session, String>`
- `Session::fork(&self) -> Session` — Zero-copy `Arc` sharing of grounded `PackedTask` (`world_bytes()`, `mind_bytes()`).
- World updates: `set_fact`, `observe`, `set_timed_fact`, `elapse`, `set_fluent`, `set_goal`, `apply_start`, `restrict_ops`.
- Queries: `state_fingerprint`, `goal_met`, `fact`, `fluent`, `plan_still_valid`.
- Planning:
  - `think(&self, budget: &ThinkBudget) -> Think`
  - `think_following(&self, prior: &Plan, from_step: usize, budget: &ThinkBudget) -> Think`
  - `replan(&self) -> Solution`, `replan_budgeted(max_evaluated, memory_mb) -> Solution`, `replan_following(prior, from_step, max_evaluated, memory_mb) -> Solution`
- **`ThinkBudget`**: `max_evaluated: Option<usize>`, `wall_ms: Option<u64>`, `memory_mb: Option<usize>`.
- **`ThinkVerdict`**: `Solved`, `Capped` (budget truncated; proves nothing), `Exhausted` (complete classical search proved unreachability).

### HDDL, FOND, and Eve APIs (`hddl`, `eve`, `planning_types`, `planning_runtime`, `policy_validation`)

- `solve_hddl(domain_src, problem_src, limits: &PlannerLimits) -> Result<UniversalPlan, HddlError>`
- `solve_hddl_from_eve(handoff: &EveHandoff, limits: &PlannerLimits) -> Result<UniversalPlan, HddlError>`
- `HddlError`: `Parse`, `Ground`, `Translate`, `Planner(PlannerError)`, `RootTaskMismatch { root_task, problem_root_network }`, `Timeout { elapsed_ms, limit_ms }`, `WorkerPanicked(String)`.
- `validate_fond_policy(problem: &PlanningProblem, plan: &UniversalPlan) -> PolicyValidationReport` (`PolicyGuarantee::{Strong, StrongCyclic, Invalid}`, sorted `reachable_states`, `reachable_goals`, `issues: Vec<PolicyIssue>`).
- `Eve::enter(request: EveRequest) -> Result<EveHandoff, EveError>`
- **`PlanningType`** (18): `Classical`, `CostOptimal`, `Numeric`, `Temporal`, `Preferences`, `Probabilistic`, `Fond`, `Conformant`, `Contingent`, `Hierarchical`, `PartialOrder`, `Workflow`, `FlowConstrained`, `ResolutionAdaptive`, `MultiAgent`, `RdfDerived`, `A2aDelegated`, `McpBound`.
- **`PlanningRail`** (11): `NativeDeterministic`, `NativeProbabilistic`, `NativeNondeterministic`, `NativeBeliefState`, `NativeHierarchical`, `NativeWorkflow`, `NativeFlowConstrained`, `NativeMultiAgent`, `GraphProjection`, `Delegation`, `CapabilityBinding`.
- **`PlanningCapability`** (31): `DeterministicState`, `SequentialPlan`, `ActionCosts`, `OptimalityProof`, `NumericFluents`, `DurativeActions`, `TemporalValidation`, `SoftGoals`, `StochasticTransitions`, `NondeterministicTransitions`, `Policy`, `PolicyValidation`, `StrongCyclicValidation`, `BeliefState`, `OpenLoopPlan`, `ObservationBranching`, `CompoundTasks`, `Methods`, `PartialOrder`, `ReceiptJoin`, `QueueState`, `WipBounds`, `ResolutionObligations`, `AgentCapabilities`, `CoordinationPolicy`, `AdmittedGraph`, `DeterministicProjection`, `DelegationEnvelope`, `ToolCapabilities`, `AuthorityBinding`, `PrimitiveClosure`.
- `route_planning_request(request: &PlanningRequest) -> Result<PlanningRoute, PlanningRouteError>` & `solve_planning_type(...)`.

### PPDDL API (`ppddl`) and `ferroplan-ppddl`

- `parse_ppddl`, `solve_ppddl`, `validate_ppddl_policy`, `simulate_ppddl`
- **`ProbabilisticObjective`**: `Auto`, `MaximizeGoalProbability`, `MinimizeGoalProbability`, `MaximizeExpectedReward`, `MinimizeExpectedReward`, `MaximizeExpectedMetric`, `MinimizeExpectedMetric`

### Validation, Trace, Readiness, and Production Surfaces

- `verify::{verify, verify_pair, VerifyCtx}` — Independent deterministic/temporal/PDDL3 plan replay & verifier.
- `trace::trace` — Step-by-step `StateSnapshot` trace.
- `reachability::BackwardSafeSet` — `from_successors`, `from_predecessors`, `is_safe`, `unsafe_count`, `depth_reached`, `saturated`.
- `operator_compiler::compile_operator` — Compile typed operator specifications.
- `production::*` — `parse_production`, `validate_plan_production`, `trace_production`, `decompose_production`, `solve_ppddl_production`, `ProductionSession`.
- `production_explain::{explain_production, decompose_production}`.
- `readiness::{capability_manifest, evaluate_readiness, solve_production, production_input_fingerprint}`.

---

## CLI Binaries and Python Bindings

### `ff` (`crates/ferroplan-cli/src/main.rs`)

- Input/output: `-o/--domain <DOMAIN>`, `-f/--problem <PROBLEM>`, `--json-request <FILE|->`, `--json`, `--ipc`
- Actions: `--validate <FILE>`, `--decompose`, `--readiness`, `--production`
- Search & budget: `--mode <auto|ff|partition|pddl3|temporal|portfolio|optimal|sat>`, `--search <auto|ehc|best-first|ehc-then-best-first>`, `--no-helpful`, `--weight-g <f64>`, `--weight-h <f64>`, `--max-evaluated <N>`, `--satisfice`, `--threads <N>`
- Production envelope limits: `--request-id <ID>`, `--max-domain-bytes <BYTES>`, `--max-problem-bytes <BYTES>`, `--max-plan-steps <N>`, `--max-output-bytes <BYTES>`, `--max-workers <N>`
- Production exit codes: `0` (`Solved`), `2` (`FP_PARSE` / `FP_MODEL` / `FP_INVALID_REQUEST` / `FP_LIMIT_INPUT`), `3` (`NoPlan`), `4` (`FP_UNSUPPORTED`), `5` (`LimitExceeded`), `7` (other refusal)

### `ferroplan-ppddl` and `ferroplan-harvest`

- `ferroplan-ppddl`: `-o/--domain <DOMAIN>`, `-f/--problem <PROBLEM>`, `--objective <ObjectiveArg>`, `--episodes`, `--seed`
- `ferroplan-harvest`: GitHub observation pack collector/compiler (`collect`, compile, replay, receipt verification)

### Python (`crates/ferroplan-py/src/lib.rs`)

PyO3 `abi3-py38` module `ferroplan` exports 4 functions: `plan`, `plan_production`, `readiness`, `version`.

---

## WASI ABI Operations (`crates/ferroplan-wasm/src/wasi_abi.rs`)

38 dispatched `op` values over linear-memory JSON (`WASI_JSON_FIELD_BYTES` bounded), plus ontology projection under `ontology/ferroplan-wasm.ttl`, `ontology/ferroplan-host-contract.ttl`, and `ggen`:

- **Stateless & FOND/HDDL** (10): `plan`, `plan_production`, `htn_plan`, `fond_policy`, `fond_policy_validate`, `fond_validate`, `hddl_solve`, `readiness`, `version`, `explain`
- **Session lifecycle & mutation** (12): `session_new`, `session_fork`, `session_free`, `session_set_goal`, `session_restrict_prefix_claims`, `session_restrict_contains`, `session_set_fact`, `session_set_timed_fact`, `session_observe`, `session_apply_start`, `session_elapse`, `session_set_fluent`
- **Session search, repair & probing** (4): `session_think`, `session_replan_following`, `session_repair`, `session_probe`
- **Session inspection & cursor** (12): `session_valid`, `session_step`, `session_suffix`, `session_advance`, `session_drop_plan`, `session_has_plan`, `session_goal_met`, `session_fact`, `session_fluent`, `session_plan_valid`, `session_world_bytes`, `session_mind_bytes`

### WASI Refusal Codes (`FP_*`)

`FP_ADAPTER`, `FP_DUPLICATE_CANDIDATE`, `FP_HDDL_GROUND`, `FP_HDDL_ROOT_MISMATCH`, `FP_HDDL_TRANSLATE`, `FP_INVALID_POLICY`, `FP_INVALID_PROBLEM`, `FP_INVALID_REQUEST`, `FP_INVARIANT`, `FP_LIMIT_CANDIDATE`, `FP_LIMIT_CANDIDATES`, `FP_LIMIT_INPUT`, `FP_LIMIT_MEMORY`, `FP_LIMIT_SEARCH`, `FP_MODEL`, `FP_PARSE`, `FP_TIMEOUT`, `FP_UNKNOWN_OP`, `FP_VALIDATION`, `FP_WORKER_PANICKED`.

### Browser `wasm-bindgen` Exports (`crates/ferroplan-wasm/src/lib.rs`)

33 public functions across top-level exports (`plan`, `plan_production`, `fond_validate`, `readiness`, `version`, `explain`) and `WasmSession` (`new`, `fork`, `set_goal`, `restrict_prefix_claims`, `think`, `replan_following`, `repair`, `probe_json`, `valid`, `step_json`, `suffix_json`, `advance`, `drop_plan`, `has_plan`, `set_fact`, `set_timed_fact`, `observe`, `goal_met`, `fact`, `restrict_contains`, `apply_start`, `elapse`, `set_fluent`, `fluent`, `plan_valid_json`, `world_bytes`, `mind_bytes`).

---

## MCP Tools (`ferroplan-mcp`)

42 tools in `ferroplan-mcp` across 5 groups:

| Group | Tools |
| :--- | :--- |
| **Stateless Planning** (`main.rs`, 4) | `solve`, `parse`, `validate`, `decompose` |
| **Session & CMCA** (`session.rs`, 9) | `session_open`, `session_observe`, `session_set_goal`, `session_think`, `session_advance`, `session_status`, `session_close`, `cmca_allocate`, `cmca_allocate_recursive` |
| **Persistent Session Control** (`session_control.rs`, 14) | `session_list`, `session_state`, `session_set`, `session_fork`, `session_replan`, `session_checkpoint`, `session_restore`, `session_verify_checkpoint`, `session_history`, `session_compare`, `session_restrict_ops`, `session_schedule_fact`, `session_apply_start`, `session_elapse` |
| **Operator Experience** (`experience.rs`, 11) | `dx_manifest`, `dx_compose`, `doctor_scan`, `doctor_explain`, `wizard_bootstrap`, `wizard_recipe`, `qol_snapshot`, `qol_batch`, `telco_envelope`, `telco_verify`, `vision_lattice` |
| **Receipt Admission** (`admission.rs`, 4) | `canonical_digest`, `bind_allocation_receipt`, `bind_plan_receipt`, `verify_receipt` |

`ferroplan-mcp-plus` exposes `initialize`, `readiness`, `version`, `plan`, `parse`, `validate`, `explain` with strict readiness gating.

---

## Environment Knobs (`FF_*`)

- **Budgets & Parallelism**: `FFDP_THREADS`, `FF_TIME_LIMIT`, `FF_MEM_BUDGET_GB`, `FF_MEM_TRIP_FRAC`, `FF_PARALLEL_RUNGS`, `FF_SEARCH_NODE_CAP`, `FF_NO_MEM_WALL`, `FF_NO_RUNG_WALLCAP`, `FF_NO_EHC_WALLCAP`, `FF_REPORT_RESERVE_SECS`
- **Grounding & Invariants**: `FF_NO_FLAT_GROUND`, `FF_NO_MCV_JOIN`, `FF_NO_STRAT_GROUND`, `FF_NO_FIXPOINT_GROUND`, `FF_NO_COND_SHARE`, `FF_NO_FACT_COMPACT`, `FF_NO_FLUENT_COMPACT`, `FF_INV` (`all`), `FF_INV_ZERO_SEED`, `FF_INV_PER_INSTANCE`, `FF_INV_NEG_TWIN`, `FF_INV_TRIM`
- **Classical Search, BFWS, & Rungs**: `FF_LAMA_NOV`, `FF_LAMA_NOV_FORGET`, `FF_NOV_REFRESH`, `FF_NOV_FORGET`, `FF_NOV_R_CAP`, `FF_LADDER_TABLE`, `FF_PARTITION_RUNG`, `FF_RB`, `FF_NO_LAMA`, `FF_NO_NOVELTY`, `FF_NO_NOVLIGHT`
- **Optimal, Symbolic & SAT**: `FF_OPT_LANE_V`, `FF_NO_LMCUT`, `FF_NO_INC_LMCUT`, `FF_OPT_PDB` (`ipdb`), `FF_OPT_SYM`, `FF_SAT_CLASSICAL`, `FF_NO_SAT`, `FF_SAT_HORIZON`, `FF_SAT_CONFLICTS`
- **PDDL3 & Preferences**: `FF_PREF_RWA`, `FF_PREF_POLISH_FRAC`, `FF_PREF_POLISH_FIRST_FRAC`, `FF_PREF_POLISH_ROUNDS`, `FF_PREF_POLISH_EVALS`, `FF_NO_PREF_POLISH`, `FF_NO_ESPC`, `FF_NO_TRAJ_END`, `FF_CONSTRAINTS_REJECT`
- **Temporal**: `FF_NO_TCOMPRESS`, `FF_TDEMAND`, `FF_TCONC`, `FF_TDECOMP`, `FF_TEMPORAL_NODE_CAP`, `FF_NO_TSYMM`, `FF_NO_TNODE_REFILL`

---

## Original Research Lineage Mapping

| Research Source (`docs/papers/`, `docs/reading-list-0.31.md`, `docs/`) | Implemented Module(s) |
| :--- | :--- |
| Hoffmann & Nebel (FF / Metric-FF) | `heuristic`, `search`, `lexer`, `parser` |
| Richter & Westphal (LAMA, JAIR 2010); Hoffmann/Porteous/Sebastia (landmarks) | `lama`, `landmarks` |
| Lipovetzky & Geffner (BFWS, AAAI 2017); Francès et al. (k-BFWS, IJCAI 2017); Katz et al. (ICAPS 2017); Singh et al. (2021); Scorpion Maidu (IPC 2023) | `novelty`, `lama` |
| Helmert, Röger, Karpas (**Stone Soup** 2011/2014); Seipp et al. (**Cedalion**, AAAI 2015) | `ladder`, `parallel`, `portfolio` |
| Corrêa et al. (**PowerLifted** join optimization, ICAPS 2020) | `ground` (MCV join, stratified & flat grounding) |
| Katz, Hoffmann & Domshlak (**Red-Black**, AAAI/ICAPS 2013, AIJ 2015) | `redblack` |
| Helmert & Domshlak (**LM-cut**); Kuroiwa et al. (Numeric LM-cut, ICAPS 2021 / JAIR 2022) | `optimal` |
| Haslum et al. (**iPDB**, AAAI 2007); Seipp, Keller & Helmert (**Saturated Cost Partitioning**, JAIR 2018/2020) | `pdb`, `vars`, `invariants` |
| Helmert (**SAS+** invariants, AIJ 2009) | `invariants`, `vars` |
| Torralba et al. (AIJ 2017); Speck et al. (JAIR 2025); SymK/SymBD (**BDD** symbolic search) | `bdd`, `symbolic` |
| Keyder & Geffner (Soft Goals, JAIR 2009); Baier, Bacchus & McIlraith (TEP automata, AIJ 2009); Richter, Thayer & Ruml (**RWA***, ICAPS 2010) | `constraints`, `pddl3`, `espc`, `selection` |
| Harder (`varisat 0.2.2` CDCL SAT); $\exists$-step & STN-taught CEGAR | `ferroplan-sat`, `sat` |
| Chen & Bercher (AAAI 2021 FOND-HTN); **Cimatti** et al. (AIJ 2003 strong/strong-cyclic) | `ferroplan-hddl`, `hddl`, `planning_runtime`, `policy_validation` |
| Dissertation Ch. 3 Theorem 3.1 (`BackwardSafeSet`) | `reachability` |
| Koenig & Sun (**LSS-LRTA*** 2009); Koenig & Likhachev (RTAA* 2006); `docs/thinker.md` | `session`, `docs/thinker.md` |
| RDF/SHACL **ggen** projection (`docs/wasm-ontology.md`) | `ontology/`, `ferroplan-wasm`, `ferroplan-cli`, `ferroplan-mcp` |
