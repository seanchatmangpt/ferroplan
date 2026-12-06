#![no_main]
use libfuzzer_sys::fuzz_target;

// Classical PDDL parsers (crates/ferroplan/src/parser.rs): must return
// Ok/Err on any input, never panic/overflow the stack.
fuzz_target!(|data: &[u8]| {
    if let Ok(src) = std::str::from_utf8(data) {
        let _ = ferroplan::parser::parse_domain(src);
        let _ = ferroplan::parser::parse_problem(src);
        let _ = ferroplan::parse(src);
    }
});
