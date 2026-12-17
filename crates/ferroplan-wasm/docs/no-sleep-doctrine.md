# no-sleep-doctrine

Standing: UNVERIFIED — law doc authored by the W18 hammer-writer; the
enforcement gate below has not been run in this lane (the writer may not
run cargo; the coordinator runs all gates).

Adapted from smalt `docs/NO_SLEEP_DOCTRINE.md`; the closed set is the
union of smalt's test-side `TIME-ADVANCE` and its lib-side census
classes (SCHEDULING | POLL-STEP | SIGNALABLE-PENDING-REDESIGN | CONTRACT).

## Statement

`std::thread::sleep` is banned in the ferroplan-wasm crate.

A sleep coordinates nothing: it guesses that time will substitute for an
observation. In tests it buys flake-or-slowness; in production it buys
races — the slept-for condition arrives early, late, or never. Time is
not a proxy for state. The correction in every case: observe, don't
wait-and-hope.

Framing: the runtime owns time; explicit state machines own readiness;
completion is an event (`Condvar::notify_all`), never a clock expiry.

## Law 1 — the closed 5-class set

Every surviving `thread::sleep` occurrence in
`crates/ferroplan-wasm/src/**/*.rs` must carry an adjacent
`SLEEP-CLASS: <class>` annotation — within 3 lines above or below —
naming exactly one class from the closed set:

- `SCHEDULING` — a real-world interval the thread idles through; the
  runtime owns time (a Condvar `wait_timeout` pacing loop).
- `POLL-STEP` — the sleep is a step inside the one audited bounded-poll
  implementation, between deadline-checked passes on a real observable.
- `SIGNALABLE-PENDING-REDESIGN` — the site awaits redesign to a
  signalable mechanism; a typed placeholder counted as redesign debt.
- `TIME-ADVANCE` — test-only: the condition under test IS a real time
  window (rate-limit boundary, lock expiry); nothing pollable.
- `CONTRACT` — pacing mandated by an external contract (wire law, rate
  limit); the contract is named beside the annotation.

A near-miss annotation or an out-of-set class is a violation, not an
exception.

## Law 2 — lawful forms (no thread::sleep needed)

1. **Condvar parking** — `Mutex` + `Condvar::wait_timeout` paces a
   monitor while staying signalable: completion does lock + store +
   `notify_all` and the monitor wakes at once. This is lawful
   SCHEDULING — the runtime owns time. (W18 landed this in the
   `concurrency_stress` deadlock watchdog in `src/wasi_abi.rs`.)
2. **Bounded observable polls** — deadline-checked poll of a real
   observable with typed immediate-fail on unexpected shape.
3. **Structural sync** — `std::thread::scope` join, channels, owned
   state: the structure itself synchronizes; no clock involved.

## Law 3 — enforcement

`crates/ferroplan-wasm/tests/no_sleep_gate_test.rs` walks
`crates/ferroplan-wasm/src/**/*.rs` and fails with file:line on any
`thread::sleep` occurrence that lacks an adjacent `SLEEP-CLASS:`
annotation from the closed set; out-of-set classes are refused; an
unreadable file is a violation, never a silent skip. Non-vacuity is
structural: the real-tree leg must see at least one scanned `.rs` file,
and positive-control temp fixtures (unclassified site refused and named,
classified site accepted, out-of-set class refused) must behave as
declared. Doc-vs-gate drift is fenced: this file must name all five
closed-set classes or the gate test fails.

## Current census (2026-12-17, W18 lane)

`grep -rn thread::sleep crates/ferroplan-wasm/src/` exits 1: zero sites.
The single prior site — the `concurrency_stress` deadlock watchdog's
100 ms poll-sleep — was replaced by the Condvar mechanism in Law 2. A
zero-site tree does not make the gate vacuous: the at-least-one-file
assertion and the positive controls carry the non-vacuity.

## Gate status

UNVERIFIED until the coordinator runs, at minimum:

```sh
cargo test -p ferroplan-wasm --test no_sleep_gate_test
```
