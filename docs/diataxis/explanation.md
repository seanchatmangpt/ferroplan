# Explanation

Conceptual overview of why `ferroplan` is built the way it is, how its algorithms connect to their original planning and formal-methods research, and what contracts govern its guarantees.

---

## Core Thesis and Evidence-Only Authority

`ferroplan` separates **model authoring and supervision** from **deterministic search**:

- **The bet**: an LLM or human supervisor should author a declarative domain/problem (PDDL, HDDL, or PPDDL) or nudge a session at runtime, rather than acting as the step-by-step planner. Once authored, `ferroplan` grounds and searches deterministically, cheaply, and inspectably.
- **Candidate-only authority**: every planning, parsing, tracing, explanation, session, WASM, and MCP surface manufactures *candidates* or *evidence* — never external actuation authority. In `capability_manifest()`, every contract carries `AuthorityClass::{CandidateOnly, EvidenceOnly, PresentationOnly}` and states that receipt closure (`BRCE`/`POWL`/`OCEL`/`Truex`) owns authoritative consequence.
- **Honest termination**: exhausting time, evaluations, or memory (`ThinkVerdict::Capped`, `Options::wall_ms`, `Options::should_continue`, `HddlError::Timeout`) never reports "unsolvable". Only complete classical search exhaustion (`ThinkVerdict::Exhausted`) or an explicit structural proof asserts unreachability.

---

## Data-Oriented Core and Grounding

Inside `crates/ferroplan`, planning runs over a compact, data-oriented representation (`PackedTask` in `packed.rs`):

- **Bitset states & CSR operator tables**: states store ground facts as `u64` bitsets (`bitset.rs`) alongside dense `f64` fluent vectors (`relevant_fluent` drops pure write-only accumulators so unsolvable counter loops still close in the visited set). Operator preconditions, adds, deletes, conditional effects, and achiever indices sit in Compressed Sparse Row (`Csr<u32>`) arrays behind `Arc`, paired with deterministic `FxHash` (`hash.rs`) and Metric-FF-compatible lexing (`lexer.rs`) so bucket order never depends on random seeds.
- **Shared monitor transitions**: PDDL3 trajectory monitors attach via `shared_cond` rather than duplicating `ops × monitors` entries inside `add_by_fact`; `PackedTask::achievers` merges an op's own adds with `monitored_ops` lazily.
- **PowerLifted-inspired join ordering and flat grounding (`ground.rs`)**: informed by Corrêa et al.'s **PowerLifted** query-optimization lineage (ICAPS 2020), parameter binding enumerations check static preconditions and stratified producer predicates as early as variables become bound (MCV join ordering). `0.32`'s flat leaf compiles actions into integer-keyed `FlatTmpl` templates so candidate filtering avoids millions of transient `(String, Vec<String>)` allocations.
- **PDDL add-wins semantics**: when a single action both deletes and adds a fact `p` (for instance across unconditional and conditional effects), `PackedTask::apply` keeps `p` true and its `(NOT (p))` complement bit false, matching PDDL and VAL rather than Metric-FF's toggle behavior.

---

## Search Ladder, BFWS, and Parallel Rungs

`ferroplan`'s classical solver combines Metric-FF's fast hill-climbing with modern width-based and landmark search:

1. **Sequential ladder (`ladder.rs`, `threads == 1` or `auto`)**: starts with Enforced Hill-Climbing (EHC) + helpful actions (`search.rs`), falling back through novelty-light (arena-allocated 88-byte nodes), **LAMA** (`lama.rs` + `landmarks.rs` — Richter & Westphal 2010, Hoffmann/Porteous/Sebastia landmarks), **BFWS** / novelty-first LAMA (`novelty.rs` — Lipovetzky & Geffner 2017 `BFWS(f5)` with `<#g, #r>` novelty, Francès et al. `k`-BFWS, Katz et al. quantified novelty, Singh et al. approximate novelty, and Scorpion Maidu's `R` refresh + forgetting), and weighted best-first (`1·g + 5·h`, plus `costs.rs` for IPC-6 `:action-costs`). Under an armed `FF_TIME_LIMIT` or `wall_ms`, each rung gets a deterministic wall slice so one stalled plateau cannot starve later rungs.
2. **Stone Soup / Cedalion measurement and Parallel Rungs (`parallel.rs`)**: `0.31` tested Helmert, Röger & Karpas's **Stone Soup** greedy slice allocator and Seipp et al.'s **Cedalion** leave-one-out portfolio evaluation across a 1,008-cell rung matrix. That measurement showed the sequential ladder already captures 94% of its single-rung oracle ceiling and domain-keyed slice tables do not generalize (`-8` held out). Instead, `--threads N >= 2` runs the full ladder alongside `N - 1` specialized rungs concurrently, each with the full wall; the first plan cancels all sibling workers.
3. **Red-Black partial delete relaxation (`redblack.rs`) & Partitioning (`partition.rs`, `resolve.rs`)**: Katz, Hoffmann & Domshlak's **Red-Black** relaxation (AAAI/ICAPS 2013, AIJ 2015) keeps selected mutex variables black (single-valued) rather than relaxing every delete, alongside `resource.rs` detection of one-hot renewable resource chains and SGPlan-style subgoal partitioning (`FF_RB=1` and `FF_PARTITION_RUNG=1` stay opt-in per cut receipts).

---

## Optimal Planning: Symbolic BDD, LM-Cut, iPDB, and SAT

When optimality is required (`Mode::Optimal`), `ferroplan` pairs symbolic set search with admissible heuristic search:

- **Invariants & SAS+ Disjoint Variable Cover (`invariants.rs`, `vars.rs`)**: following Helmert (AIJ 2009), lifted invariant synthesis finds sound at-most-one mutex groups (with `0.32`'s zero-counted seed, per-instance filtering, negative-twin grouping, and Helmert Fig. 17 trimming behind `FF_INV_*` / `FF_INV_TRIM`). `vars.rs` builds a disjoint **SAS+** multi-valued variable cover over the propositional bitset.
- **Symbolic Bidirectional BDD Search (`bdd.rs`, `symbolic.rs`)**: introduced as `Mode::Optimal`'s default front end in `0.32 Lane V.2` (toggleable via `FF_OPT_LANE_V=0`), `symbolic.rs` implements bidirectional uniform-cost search over state sets represented as Binary Decision Diagrams (**BDD**s) in the Torralba et al. (AIJ 2017) / Speck et al. (JAIR 2025) / SymK lineage using Kissmann-Edelkamp variable ordering. Every plan extracted from the forward/backward BDD intersection is independently replayed on `PackedTask` before return.
- **A* + LM-cut & iPDB (`optimal.rs`, `pdb.rs`)**: falls back to (or runs directly with `FF_OPT_LANE_V=0`) A* with incremental **LM-cut** (Helmert & Domshlak, extended with Kuroiwa et al. 2021/2022 numeric LM-cut concepts) and symmetry pruning (`FF_OPT_SYM`). `pdb.rs` implements Haslum et al.'s **iPDB** pattern selection (AAAI 2007) under Seipp, Keller & Helmert's **Saturated Cost Partitioning** (JAIR 2018/2020), kept opt-in via `FF_OPT_PDB=ipdb`.
- **Bounded SAT Compilation (`sat.rs`, `ferroplan-sat`)**: encodes pure-STRIPS slices into $\exists$-step CNF layers and temporal tasks into snap events with STN-taught CEGAR, driving the in-tree CDCL solver absorbed from `varisat 0.2.2`. Unsupported task shapes decline explicitly rather than guessing.

---

## PDDL3 Monitors, ESPC, RWA*, and One-Grounding Polish

PDDL3 combines hard trajectory constraints with soft goal/trajectory preferences:

- **Trajectory monitor compilation (`constraints.rs`)**: following Keyder & Geffner (JAIR 2009) and Baier, Bacchus & McIlraith (AIJ 2009), untimed modal operators (`always`, `sometime`, `at-most-once`, `sometime-after`, `sometime-before`, `at end`) compile into finite-state monitor automata using `When` conditional effects. Hard constraints latch a forced-terminal `TRAJ-END` action (or goal-side compilation via `FF_NO_TRAJ_END=1`), while `simplify_static` drops tautological instances before grounding blows up.
- **Incumbent zero, closed-form selection, and one-grounding polish (`pddl3.rs`, `selection.rs`)**: instead of starting empty on preference tasks, the solver first solves the hard goals as a floor (`SeedTask`). `polish_first` / `polish` reuses that plain `PackedTask` via `Arc` goal swaps and op-penalty tables, while `selection.rs` solves zero-action-cost preference subsets in closed form (`tpp`). Every candidate is priced by independent replay (`VerifyCtx`).
- **ESPC & RWA* (`espc.rs`, `pddl3.rs`)**: tightens violation weights and anytime upper bounds until the wall or memory ceiling (`FF_MEM_BUDGET_GB`) stops refinement; Richter, Thayer & Ruml's **RWA*** (*The Joy of Forgetting*, ICAPS 2010) is available opt-in via `FF_PREF_RWA=1`.

---

## Temporal Planning, Compression, Scheduling, and Orbits

PDDL2.1 planning (`Mode::Temporal`, `temporal.rs`) models durative actions (`at start`, `over all`, `at end`), timed initial literals, duration inequalities, and `?duration`-dependent numeric effects:

- **Classical compression (`tcompress.rs`)**: when a temporal problem requires no genuine concurrency, `tcompress` solves the snapped classical relaxation, left-shifts actions back onto a valid concurrent timeline, and verifies the schedule against the original temporal semantics.
- **Concurrent actor repacking (`tsched.rs`)**: repacks sequential temporal plans onto domain actor objects (`FF_TCONC`, `FF_TDEMAND`) so independent work overlaps across crews/machines and makespan shrinks.
- **Object-symmetry orbits (`orbits.rs`)**: collapses interchangeable objects into symmetry orbits so temporal search avoids exponential permutations.
- **Goal decomposition (`tresolve.rs`, `api::decompose`)**: splits large conjunctive temporal goals into ordered, independently solvable `Contract`s and welds them along a global timeline offset.

---

## FOND-HTN Policies and the Eve Handoff

Non-deterministic hierarchical planning (`ferroplan-hddl`, `hddl.rs`, `planning_runtime.rs`, `planning_types.rs`) solves a distinct problem class from deterministic search:

- **State representation**: a policy maps composite `(task-network frontier, ground-fact state)` pairs (**Chen & Bercher**, AAAI 2021) to chosen actions and their full set of non-deterministic `oneof` outcomes (including empty no-change `()` outcomes and `:probabilistic` weight preservation).
- **Strong vs. Strong-Cyclic fixpoints**: `fond_policy` builds the acyclic strong least fixpoint (bounded execution, no fairness required); on `NoPlan`, `fond_policy_strong_cyclic` implements **Cimatti** et al. (AIJ 2003) two-phase reachability with a committable-goal-progress prune (eliminating goal-unreachable self-loops) to admit retry loops under fairness.
- **Strict `oneof` & Eve boundaries**: `ferroplan-hddl` (`#![forbid(unsafe_code)]`) validates type hierarchies, arities, ordering cycles, and `oneof` placement up front, refusing `when` inside `oneof` instead of silently dropping conditional effects. `Eve::enter` projects human purpose into `EveHandoff`; `solve_hddl_from_eve` enforces exact agreement between Eve's `root_task` and any `:htn` network (`HddlError::RootTaskMismatch`).
- **Independent policy court (`policy_validation.rs`)**: `validate_fond_policy` reconstructs the policy transition graph without sharing fixpoint code with the synthesizer, checking outcome sets, probability mass (`1_000_000 ppm`), and `Strong` vs `StrongCyclic` progress.

---

## PPDDL Explicit-MDP Synthesis

`ppddl.rs` handles stochastic PPDDL 1.0 domains by building an explicit Markov Decision Process over reachable states (under explicit bounds on states, transitions, and value cells) and running value iteration toward `ProbabilisticObjective` (goal probability, expected reward, or expected metric). Policies are validated (`validate_ppddl_policy`) and evaluated via Monte Carlo simulation (`simulate_ppddl`).

---

## Reachability, Introspection, and Visualization

- **Backward safety reachability (`reachability.rs`)**: implements Dissertation Chapter 3 Theorem 3.1 (`S_safe = X \ \cup_k Reach^-k(S_prohibited)` via `BackwardSafeSet`), computing depth-bounded or saturated backward BFS over predecessor/successor graphs in `O(|E| + |X|)` time with a `saturated()` certificate distinguishing full closure from depth-bounded checks.
- **Plan introspection (`introspect.rs`)**: makes solved plans legible by extracting last-achiever causal links for classical steps and `over all` invariant spans for temporal durative steps.
- **View-agnostic graph projection (`viz.rs`)**: classifies domain predicates by arity and argument types into location nodes, mobile entities, and static edges for `ferroplan-bevy` and browser UIs without coupling GUI dependencies into `ferroplan`.

---

## Many-Minds Sessions, Prefix-Following, and `Thinker`

`Session` (`session.rs`) separates **world grounding** from **agent mind state**:

- **Zero-copy world sharing**: `Session::fork()` clones only small dynamic vectors (`mind_bytes()`), keeping CSR operator tables, fact/fluent maps, and invariants behind `Arc` (`world_bytes()`). `session_probe` evaluates counterfactual observations across candidate forks without mutating the parent mind.
- **Prefix-following stability (`think_following` / `session_repair`)**: `replan_following` replays the longest still-applicable prefix of `prior_plan[from_step..]` at zero search cost and searches only for a tail from where execution broke, falling back to an unbiased `think` only if no valid tail exists.
- **Re-entrant `Thinker` roadmap (`docs/thinker.md`)**: designs the three-tier progression from `Session` + `CallBudget` (`Tier 1`: non-blocking `spawn_think` actor with `Progress` snapshots; `Tier 2`: resumable step-budgeted `Thinker` engine; `Tier 3`: real-time **LSS-LRTA*** / RTAA* heuristic learning `Session::act` loop).

---

## Evidence-Only Authority and `ferroplan-runtime`

Downstream orchestration and ontology generation live outside the planner core:

- **Ontology-driven `ggen` projection (`docs/wasm-ontology.md`)**: `ontology/ferroplan-wasm.ttl`, `ontology/ferroplan-host-contract.ttl`, and `ontology/ferroplan-options.ttl` drive `ggen` code generation for CLI option enums (`crates/ferroplan-cli/src/generated/options.rs`), WASI capability registries, and Elixir Beam host bindings while isolating handwritten `fp_alloc`/`fp_call`/`fp_dealloc` ABI shells.
- **`ferroplan-mcp`**: exposes 42 tools over `rmcp` (stateless planning, session control, checkpoints/history/comparison, operator DX wizards/batches, and CMCA + BLAKE3 receipt binding), plus `ferroplan-mcp-plus` for readiness-gated serving.
- **`ferroplan-runtime`**: isolates multi-plan provider switching, leases, circuit breakers, WIP-bounded schedulers, backoff, epochs, health, telemetry, OCEL/POWL/TLA/trim-tab evidence structures, and replay verification from `ferroplan`.

---

## Verification and Benchmarking Discipline

Every subsystem is verified against independent oracles rather than trusting the solver to grade itself:

- **Plan, policy & SAT verification**: deterministic/temporal/PDDL3 plans are validated by [VAL](https://github.com/KCL-Planning/VAL) and `ferroplan::verify`; FOND policies by `validate_fond_policy`; SAT models by direct CNF clause evaluation in `ferroplan-sat/tests/satdiff.rs`.
- **Crucible benchmark referee (`crucible/`)**: `crucible`, `crucible-core`, and `crucible-publish` sweep 32 IPC boards (8,444 instances from IPC-5 through IPC-2026) under contention-monitored single- and multi-core budgets, tracking **rows**, **points**, and **proofs**, while keeping negative lanes recorded honestly.
