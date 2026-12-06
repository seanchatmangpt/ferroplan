#![no_main]
use libfuzzer_sys::fuzz_target;

// HDDL parsers (crates/ferroplan-hddl/src/parser.rs), default and
// explicit-small depth budgets.
fuzz_target!(|data: &[u8]| {
    if let Ok(src) = std::str::from_utf8(data) {
        let _ = ferroplan_hddl::parser::parse_domain(src);
        let _ = ferroplan_hddl::parser::parse_problem(src);
        let _ = ferroplan_hddl::parser::parse_domain_with_budget(src, 8);
        let _ = ferroplan_hddl::parser::parse_problem_with_budget(src, 8);
    }
});
