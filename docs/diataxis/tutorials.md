# Tutorials

These five hands-on lessons introduce `ferroplan` step by step. Follow them in order if you are new to the workspace; each lesson leaves you with a concrete working artifact.

---

## Lesson 1: Your First PDDL Plan with `ff`

In this lesson you will build the `ff` CLI, solve a temporal logistics problem from the repository's example suite, inspect the structured JSON output, and independently validate the resulting plan.

### 1. Build the CLI

From the workspace root:

```sh
cargo build -p ferroplan-cli --bin ff
```

### 2. Solve an example problem

Run `ff` using Metric-FF-compatible `-o` (domain) and `-f` (problem) flags against the `logistics` example (`examples/logistics/domain.pddl` and `examples/logistics/p1.pddl`):

```sh
cargo run -p ferroplan-cli --bin ff -- \
  -o examples/logistics/domain.pddl \
  -f examples/logistics/p1.pddl
```

Because `examples/logistics/domain.pddl` uses `:durative-actions` and `:numeric-fluents`, `--mode auto` automatically selects temporal planning and prints the time-stamped steps and makespan.

### 3. Request structured JSON and save a plan file

Re-run with `--json` to inspect the full `Solution` payload (`solved`, `mode`, `plan`, `statistics`, `notes`):

```sh
cargo run -p ferroplan-cli --bin ff -- \
  -o examples/logistics/domain.pddl \
  -f examples/logistics/p1.pddl \
  --json > /tmp/p1-solution.json
```

And emit IPC-formatted steps to a plan file for validation:

```sh
cargo run -p ferroplan-cli --bin ff -- \
  -o examples/logistics/domain.pddl \
  -f examples/logistics/p1.pddl \
  --ipc > /tmp/p1.plan
```

### 4. Independently validate the plan

Pass `--validate /tmp/p1.plan` to check the plan against the domain and problem without running search:

```sh
cargo run -p ferroplan-cli --bin ff -- \
  -o examples/logistics/domain.pddl \
  -f examples/logistics/p1.pddl \
  --validate /tmp/p1.plan
```

---

## Lesson 2: Embedding `ferroplan` in Rust

In this lesson you will call `ferroplan::parse` and `ferroplan::solve` directly from Rust code.

### 1. Check syntax before grounding

`ferroplan::parse` inspects a single domain or problem string without grounding or searching:

```rust
use ferroplan::{parse, solve, Mode, Options, Search};

fn run_example(domain_src: &str, problem_src: &str) -> Result<(), Box<dyn std::error::Error>> {
    let domain_report = parse(domain_src);
    assert!(domain_report.ok, "domain parse error: {:?}", domain_report.error);
    assert_eq!(domain_report.kind.as_deref(), Some("domain"));

    let problem_report = parse(problem_src);
    assert!(problem_report.ok, "problem parse error: {:?}", problem_report.error);
    assert_eq!(problem_report.kind.as_deref(), Some("problem"));

    // 2. Configure bounded solver options
    let opts = Options {
        mode: Mode::Auto,
        search: Search::Auto,
        threads: 2,
        wall_ms: Some(5_000),
        ..Options::default()
    };

    // 3. Solve and inspect the Solution
    let sol = solve(domain_src, problem_src, &opts)?;
    if sol.solved {
        let plan = sol.plan.as_ref().expect("solved=true carries a plan");
        println!(
            "Solved in {:?} mode: {} steps, {} states evaluated",
            sol.mode, plan.length, sol.statistics.evaluated_states
        );
        for step in &plan.steps {
            println!("  {}: {} {:?}", step.index, step.action, step.args);
        }
    } else {
        println!("No plan within budget. Notes: {:?}", sol.notes);
    }
    Ok(())
}
```

### 2. Notice the contract

- `sol.solved == false` is a normal return value (e.g., `wall_ms` elapsed), not an `Err`; `SolveError` is reserved for invalid input, parse failures, or unsupported modeling features.
- `plan.steps` always provides candidate steps only — `ferroplan` never mutates external state or grants actuation authority.

---

## Lesson 3: Stateful Planning and Replanning with `Session`

When an agent acts in a changing world, re-parsing and re-grounding on every observation wastes time. `Session` grounds the world once behind shared `Arc` tables and lets you observe, fork, and follow prior plans.

### 1. Open a session and compute an initial plan

```rust
use ferroplan::{Options, Session, ThinkBudget, ThinkVerdict};

fn agent_loop(domain_src: &str, problem_src: &str) -> Result<(), String> {
    let mut session = Session::new(domain_src, problem_src, &Options::default())?;
    let budget = ThinkBudget {
        max_evaluated: Some(50_000),
        wall_ms: Some(2_000),
        memory_mb: Some(256),
    };

    let initial = session.think(&budget);
    assert_eq!(initial.verdict, ThinkVerdict::Solved);
    let prior_plan = initial.solution.plan.expect("initial plan");

    // 2. Fork a counterfactual mind without copying the grounded world
    let mut counterfactual = session.fork();
    assert_eq!(session.world_bytes(), counterfactual.world_bytes());

    // 3. Apply observations on the fork and follow the remaining suffix
    let surprises = counterfactual.observe(&[("(AT TRUCK1 DEPOT2)", true)])?;
    println!("Observed surprises: {surprises:?}");

    let repaired = counterfactual.think_following(&prior_plan, 0, &budget);
    println!(
        "Follow verdict: {:?}, evals: {}, capped: {}",
        repaired.verdict, repaired.spent_evals, repaired.capped
    );
    Ok(())
}
```

### 2. What you just learned

- `session.fork()` shares the immutable grounded `PackedTask` via `Arc` (`world_bytes()`), allocating only the thin per-mind state (`mind_bytes()`).
- `think_following(&prior_plan, from_step, &budget)` replays the still-applicable suffix of `prior_plan` first, only searches the broken tail, and falls back to `think` if needed.
- `ThinkVerdict::Capped` tells you a budget stopped search; `ThinkVerdict::Exhausted` appears only when a complete classical search actually proved the goal unreachable from the current state.

---

## Lesson 4: Solving an HDDL / FOND Task

`ferroplan-hddl` and `ferroplan::hddl` compile hierarchical domains with `oneof` non-deterministic effects into explicit FOND policies.

### 1. Validate an HDDL file pair from the command line

`ferroplan-hddl` ships a standalone file-validation example (`crates/ferroplan-hddl/examples/validate_files.rs`):

```sh
cargo run -p ferroplan-hddl --example validate_files -- \
  crates/ferroplan/tests/fixtures/sa2a-v26.9.17/sa2a-v26.9.17-domain.hddl \
  crates/ferroplan/tests/fixtures/sa2a-v26.9.17/sa2a-v26.9.17-problem.hddl
```

### 2. Solve and independently validate the FOND policy in Rust

```rust
use ferroplan::{solve_hddl, validate_fond_policy, PlannerLimits};

fn run_hddl(domain_hddl: &str, problem_hddl: &str) -> Result<(), Box<dyn std::error::Error>> {
    let limits = PlannerLimits {
        max_wall_ms: 10_000,
        ..PlannerLimits::default()
    };
    let plan = solve_hddl(domain_hddl, problem_hddl, &limits)?;
    println!("Synthesized FOND policy with {} entries", plan.policy.len());
    Ok(())
}
```

When you also hold the explicit `PlanningProblem`, call `validate_fond_policy(&problem, &plan)` to verify independently whether the policy holds a `PolicyGuarantee::Strong` or `PolicyGuarantee::StrongCyclic` certificate.

---

## Lesson 5: Calling `ferroplan` over WASI and MCP

`ferroplan` exposes identical core capabilities to WebAssembly hosts and AI tool clients.

### 1. Inspect the readiness manifest over the CLI

```sh
cargo run -p ferroplan-cli --bin ff -- --readiness
```

This emits the canonical `CapabilityManifest` with all 21 `fp.*` contracts and its domain-separated SHA-256 fingerprint.

### 2. Run the MCP server (`ferroplan-mcp`)

Start the stdio MCP server (42 tools covering stateless PDDL solving, persistent sessions, session control, operator DX/wizard/batch tools, and BLAKE3 receipt binding):

```sh
cargo run -p ferroplan-mcp --bin ferroplan-mcp
```

Or run the lighter readiness-focused MCP+ binary (`ferroplan-mcp-plus`):

```sh
cargo run -p ferroplan-mcp --bin ferroplan-mcp-plus
```

### 3. Build the WASM browser demo locally

```sh
sh crates/ferroplan-wasm/build.sh
```

The generated bundle under `crates/ferroplan-wasm/web/` serves `index.html`, `village-live.html`, and `bazaar-live.html`, and supports opt-in offline caching via `sw.js`.
