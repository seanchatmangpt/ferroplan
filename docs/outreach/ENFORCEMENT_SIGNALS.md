# ferroplan — Enforcement Signals & Outbound Brief

> **Repo:** `ferroplan` (`/Users/sac/ferroplan`)
> **HEAD:** `b6b90db2f8747fb65f291e3b39525ed25d488aed` (`main`)
> **Workspace Version:** `0.31.0` (`MIT OR Apache-2.0`, Rust edition `2021`, MSRV `1.74`)
> **Standing:** `PARTIAL_ALIVE` (source-inspected; no build, test, clippy, or WASI execution was run during this documentation pass)
> **Machine-readable companion:** [`signals.json`](signals.json)

---

## Positioning Summary

`ferroplan` is a Rust PDDL/PPDDL/HDDL planning engine (`496` `.rs` files across `8` workspace crates plus standalone `ferroplan-py` and `crucible`). Its core architectural claim is modest and inspectable: keep LLMs as *authors and supervisors* of planning models, while moving parsing, grounding, search, validation, and evidence sealing into deterministic code that separates **candidate generation** from **execution authority**.

On benchmarks, [`STANDINGS.md`](../../STANDINGS.md) reports **67% coverage (5,698/8,444) across 32 IPC boards** on `m5-air`, including **685 certified optima**, under ~1/30th of official competition budgets (60 s satisficing/temporal, 300 s marked entry). It also openly reports its weakest tracks (`constraints`: 28/120 = 23%, `2023 numeric-opt`: 82/400 = 20%, `2023 seq-opt`: 33/140 = 24%).

This document catalogs 15 concrete enforcement signals grounded directly in repository source files, alongside explicit limits for each.

---

## Signal Matrix

| ID | Signal | Category | Primary Evidence | Key Limit |
| :--- | :--- | :--- | :--- | :--- |
| `SIG-01` | PDDL3 monitor compilation + independent replay verifier | `semantic_validation` | [`constraints.rs`](../../crates/ferroplan/src/constraints.rs), [`verify.rs`](../../crates/ferroplan/src/verify.rs) | Weakest IPC board (`28/120`); `hold-during`/`hold-after` rejected by name |
| `SIG-02` | Independent FOND policy validator | `policy_verification` | [`policy_validation.rs`](../../crates/ferroplan/src/policy_validation.rs) | Evidence only; `StrongCyclic` relies on fairness assumptions |
| `SIG-03` | Bounded `candidate_only` production envelopes | `boundary_containment` | [`production.rs`](../../crates/ferroplan/src/production.rs), [`readiness.rs`](../../crates/ferroplan/src/readiness.rs) | Parser runs in-process (not a sandbox per [`SECURITY.md`](../../SECURITY.md)) |
| `SIG-04` | WASI linear-memory request length caps | `memory_safety_boundary` | [`l18_abi_bounds.rs`](../../crates/ferroplan-wasm/tests/l18_abi_bounds.rs), [`wasi_abi.rs`](../../crates/ferroplan-wasm/src/wasi_abi.rs) | Live call tests require `wasm32-wasip1` runner |
| `SIG-05` | WASI ABI ontology drift court | `contract_drift_detection` | [`abi_ontology_drift.rs`](../../crates/ferroplan-wasm/tests/abi_ontology_drift.rs), [`ferroplan-wasm.ttl`](../../ontology/ferroplan-wasm.ttl) | Source-text check; browser `src/lib.rs` excluded |
| `SIG-06` | MCP tool-surface ontology drift court | `contract_drift_detection` | [`mcp_ontology_drift.rs`](../../crates/ferroplan-mcp/tests/mcp_ontology_drift.rs), [`main.rs`](../../crates/ferroplan-mcp/src/main.rs) | Surface alignment only; stdio inherits caller OS authority |
| `SIG-07` | MCP BLAKE3 evidence admission receipts | `audit_lineage` | [`admission.rs`](../../crates/ferroplan-mcp/src/admission.rs), [`checkpoint8_refusals.rs`](../../crates/ferroplan-mcp/tests/checkpoint8_refusals.rs) | Witnesses supplied payloads; does not authenticate callers |
| `SIG-08` | Counterfactual probe guards & shared repair router | `input_integrity` | [`probe_guard.rs`](../../crates/ferroplan-wasm/src/probe_guard.rs), [`dfcm_route.rs`](../../crates/ferroplan-wasm/src/dfcm_route.rs) | Halts contradictory forks; cannot verify external sensor truth |
| `SIG-09` | HDDL pre-grounding static gate & Eve root mismatch refusal | `hierarchical_validation` | [`validate.rs`](../../crates/ferroplan-hddl/src/validate.rs), [`hddl.rs`](../../crates/ferroplan/src/hddl.rs) | Bounded well-formedness gate; HTN search is structural only |
| `SIG-10` | Kernel-measured resident memory wall (bounded work) | `resource_governance` | [`mem.rs`](../../crates/ferroplan/src/mem.rs) | Not armed on first-attempt searches; `None` on WASM |
| `SIG-11` | Temporal compression declines & post-schedule validation | `temporal_soundness` | [`tcompress.rs`](../../crates/ferroplan/src/tcompress.rs), [`temporal.rs`](../../crates/ferroplan/src/temporal.rs) | Top doc comment partially stale; continuous `#t` unsupported |
| `SIG-12` | WASM no-sleep structural enforcement gate | `concurrency_hygiene` | [`no_sleep_gate_test.rs`](../../crates/ferroplan-wasm/tests/no_sleep_gate_test.rs), [`no-sleep-doctrine.md`](../../crates/ferroplan-wasm/docs/no-sleep-doctrine.md) | Doc notes `UNVERIFIED` in writer lane; `ferroplan-wasm/src` only |
| `SIG-13` | Bounded backward-reachability safe-set compiler | `safety_analysis` | [`reachability.rs`](../../crates/ferroplan/src/reachability.rs) | Explicit materialized graphs within `max_depth` only |
| `SIG-14` | In-tree SAT solver differential verification | `solver_verification` | [`crates/ferroplan-sat/src/lib.rs`](../../crates/ferroplan-sat/src/lib.rs), [`satdiff.rs`](../../crates/ferroplan-sat/tests/satdiff.rs) | Stock CDCL heuristics; no DRAT/LRAT UNSAT proofs |
| `SIG-15` | Runtime authority lattice & exact-subject receipt types | `control_plane_primitives` | [`authority.rs`](../../crates/ferroplan-runtime/src/authority.rs), [`exact_subject.rs`](../../crates/ferroplan-runtime/src/exact_subject.rs), [`receipt.rs`](../../crates/ferroplan-runtime/src/receipt.rs) | Minimal value-level checks, not cryptographic attestation |

---

## Detailed Signal Notes

### 1. Independent Verification Over Self-Certification (`SIG-01`, `SIG-02`, `SIG-11`, `SIG-14`)
- **PDDL3 trajectory constraints:** [`constraints.rs`](../../crates/ferroplan/src/constraints.rs) compiles six untimed modal operators (`always`, `sometime`, `at-most-once`, `sometime-after`, `sometime-before`, `at end`) into monitor automata latched by a forced-terminal `TRAJ-END` action, and timed `within`/`always-within` on temporal paths. [`verify.rs`](../../crates/ferroplan/src/verify.rs) folds the *original* `(:constraints ...)` semantics instead of reading the compiled monitor bits. Unsupported operators (`hold-during`, `hold-after`, timed operators on clockless classical tasks) are rejected by name.
- **FOND policies:** [`policy_validation.rs`](../../crates/ferroplan/src/policy_validation.rs) shares no fixpoint code with the synthesizer. It checks probability mass (`PROBABILITY_SCALE = 1_000_000`), transition targets, and reachability to classify candidates as `Strong`, `StrongCyclic`, or `Invalid` with typed `PolicyIssue` codes.
- **Temporal compression:** [`tcompress.rs`](../../crates/ferroplan/src/tcompress.rs) explicitly declines soft trajectory constraints, `hold-during`/`hold-after`, timed initial literals, unconstrained durations, required concurrency, and actor-scheduler mode (`FF_TCONC=1`). Produced schedules must pass `temporal::validate` against the original durative specification before being returned.
- **In-tree SAT:** [`crates/ferroplan-sat/src/lib.rs`](../../crates/ferroplan-sat/src/lib.rs) (absorbed from `varisat` 0.2.2) uses [`satdiff.rs`](../../crates/ferroplan-sat/tests/satdiff.rs) to check DIMACS verdicts and evaluate every SAT model directly against its CNF clauses.

### 2. Typed Refusals & Boundary Containment (`SIG-03`, `SIG-04`, `SIG-08`, `SIG-09`, `SIG-10`)
- **Production envelopes:** [`production.rs`](../../crates/ferroplan/src/production.rs) and [`readiness.rs`](../../crates/ferroplan/src/readiness.rs) enforce hard caps on input bytes (`64 MiB`), output bytes (`64 MiB`), trace steps (`100_000`), PPDDL dimensions, and session memory, returning `ferroplan.operation.v1` envelopes stamped `CANDIDATE_AUTHORITY = "candidate_only"`.
- **WASI length bounds:** [`l18_abi_bounds.rs`](../../crates/ferroplan-wasm/tests/l18_abi_bounds.rs) pins `FP_MAX_REQUEST_BYTES` checks in [`wasi_abi.rs`](../../crates/ferroplan-wasm/src/wasi_abi.rs) so oversized lengths return `FP_LIMIT_INPUT` before dereferencing host pointers.
- **Counterfactual probe guards:** [`probe_guard.rs`](../../crates/ferroplan-wasm/src/probe_guard.rs) and [`dfcm_route.rs`](../../crates/ferroplan-wasm/src/dfcm_route.rs) share one admission implementation across WASI and browser builds (`MAX_PROBE_CANDIDATES = 32`, `MAX_PROBE_OBSERVATIONS = 1_024`, `MAX_PROBE_FACT_BYTES = 4_096`, `MAX_PROBE_ID_BYTES = 256`), refusing duplicate IDs and case/whitespace-normalized contradictory observations before any fork occurs.
- **HDDL pre-grounding gate:** [`validate.rs`](../../crates/ferroplan-hddl/src/validate.rs) blocks duplicate definitions, cyclic type hierarchies, arity mismatches, undeclared variables/constants, and dangling or cyclic subtask orderings prior to grounding. [`hddl.rs`](../../crates/ferroplan/src/hddl.rs) refuses conflicting Eve handoff roots (`HddlError::RootTaskMismatch`), pipeline timeouts (`HddlError::Timeout`), and worker panics (`HddlError::WorkerPanicked`).
- **Resident memory wall:** [`mem.rs`](../../crates/ferroplan/src/mem.rs) reads kernel RSS (`/proc/self/status` on Linux, `task_info` on macOS) without adding `libc`, tripping at `TRIP_FRAC = 0.75` of `FF_MEM_BUDGET_GB` inside bounded optional work so an incumbent plan can still return cleanly.

### 3. Contract Drift Courts, Receipt Chains & Hygiene Gates (`SIG-05`, `SIG-06`, `SIG-07`, `SIG-12`, `SIG-13`, `SIG-15`)
- **WASI & MCP drift courts:** [`abi_ontology_drift.rs`](../../crates/ferroplan-wasm/tests/abi_ontology_drift.rs) and [`mcp_ontology_drift.rs`](../../crates/ferroplan-mcp/tests/mcp_ontology_drift.rs) enforce bidirectional agreement between live Rust handlers/error literals and ontology TTL specs, with negative self-tests that mutate in-memory inputs to verify the courts fail when drift is introduced.
- **MCP BLAKE3 receipts:** [`admission.rs`](../../crates/ferroplan-mcp/src/admission.rs) uses `#[serde(deny_unknown_fields)]` and binds recursively key-sorted canonical JSON into BLAKE3 envelopes chained by predecessor commitment hashes and a pinned BCINR revision (tested over stdio JSON-RPC in [`checkpoint8_refusals.rs`](../../crates/ferroplan-mcp/tests/checkpoint8_refusals.rs)).
- **WASM no-sleep gate:** [`no_sleep_gate_test.rs`](../../crates/ferroplan-wasm/tests/no_sleep_gate_test.rs) enforces [`no-sleep-doctrine.md`](../../crates/ferroplan-wasm/docs/no-sleep-doctrine.md) by failing on any `thread::sleep` in `crates/ferroplan-wasm/src/**/*.rs` lacking an adjacent `SLEEP-CLASS:` annotation from the closed 5-class set (`SCHEDULING`, `POLL-STEP`, `SIGNALABLE-PENDING-REDESIGN`, `TIME-ADVANCE`, `CONTRACT`).
- **Reachability & authority primitives:** [`reachability.rs`](../../crates/ferroplan/src/reachability.rs) reports `depth_reached` and `saturated` alongside `BackwardSafeSet` bitsets so depth-capped searches are never confused with exhaustive closure. [`ferroplan-runtime`](../../crates/ferroplan-runtime/src/lib.rs) defines minimal `Authority` (`Observe < Select < Construct < Do`), `ExactSubject`, and `Receipt` types.

---

## Known Limits & Honest Caveats

- **Verification standing:** No build, test suite, clippy check, or `wasm32-wasip1` runner was executed during this pass; standing is recorded as `PARTIAL_ALIVE`.
- **Host containment:** Per [`SECURITY.md`](../../SECURITY.md), the PDDL/HDDL parser is *not* a sandbox (it runs in the caller's process), and `ferroplan-mcp` inherits the caller's OS authority over stdio.
- **Feature & benchmark gaps:**
  - IPC-5 PDDL3 constraints (`28/120` = 23%) are the weakest board; `hold-during` and `hold-after` are refused by name.
  - Continuous (`#t`) temporal effects and dynamic (`:derived`) predicates over mutable facts are unsupported.
  - `planning_runtime::hierarchical_plan` performs structural HTN decomposition only (it does not prove precondition/effect goal reachability).
  - `mem.rs` does not arm on first-attempt searches and returns `None` on WASM/unsupported kernels.
  - `ferroplan-runtime`'s `authority.rs`, `exact_subject.rs`, and `receipt.rs` are small value-level checks, not cryptographic attestation or runtime isolation.
  - Several 0.31/0.32 experimental lanes (`FF_LAMA_TYPE`, `FF_LAMATYPE_RUNG`, `FF_OPT_PDB=ipdb`, `FF_RB=1`, `FF_PREF_RWA=1`, `FF_LADDER_TABLE`) remain opt-in after mixed or negative benchmark reads.
- **Documentation drift observed in-repo:**
  - [`README.md`](../../README.md) still mentions workspace version `0.29.0` and commit `9cea4c1` in its bottom status table while [`Cargo.toml`](../../Cargo.toml) is `0.31.0` and `HEAD` is `b6b90db`. It also notes that the GitHub Pages `/demo/` and `/gui/` URLs returned 404 on `2026-12-08`.
  - [`tcompress.rs`](../../crates/ferroplan/src/tcompress.rs) has a partially stale top-of-file doc comment describing trajectory constraints as declined, whereas `declines()` permits hard untimed/relaxable constraints by default (Lane K; `FF_TCOMPRESS_TRAJ=0` disables).
  - [`no-sleep-doctrine.md`](../../crates/ferroplan-wasm/docs/no-sleep-doctrine.md) records its own standing as `UNVERIFIED` when written.

---

## Outbound Brief

### Target Personas
1. **Staff/Principal AI Platform Engineers** building LLM-to-tool or multi-agent planning stacks that need inspectable models instead of fragile prompt chains.
2. **Verification & Runtime Safety Leads** hardening MCP/WASM tool boundaries against schema drift, malformed inputs, and silent error truncation.
3. **Applied Planning / Operations Research Engineers** evaluating deterministic Rust solvers with PDDL/HDDL/temporal/numeric coverage.
4. **Robotics & Simulation Platform Engineers** embedding budget-bounded replanning (`Session`) with explicit refusal semantics.

### Core Angle
Use LLMs to author and supervise readable PDDL/HDDL models; use `ferroplan` to enforce deterministic parsing, capped production envelopes, independent verification (PDDL3, FOND, temporal compression, SAT), bidirectional ontology drift courts, and BLAKE3 receipt chaining—while publishing weak boards, unsupported operators, and operational boundaries upfront.

### Disclaimers (Required in Outreach)
- `ferroplan` outputs candidate plans, policies, and evidence receipts only; it does not grant actuation authority or replace host sandboxing, OS access controls, or human review.
- Exact-head CI at `b6b90db2f8747fb65f291e3b39525ed25d488aed` was not executed during this pass (`PARTIAL_ALIVE`).
- IPC placements compare coverage rates against located entrants under ~1/30th of official competition time budgets; they are not apples-to-apples leaderboard rankings.

### Suggested Call to Action
Evaluate `ferroplan` on one real domain/problem pair via the `ff` CLI or `ferroplan-mcp` with explicit wall/memory limits, inspect the typed refusal and `OperationEnvelope` output, and compare your constraint requirements against [`STANDINGS.md`](../../STANDINGS.md) and the known limits above.
