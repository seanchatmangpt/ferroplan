#![no_main]
use libfuzzer_sys::fuzz_target;

// PPDDL parser: input is split at the first NUL byte into (domain, problem);
// with no NUL the same text is used for both.
fuzz_target!(|data: &[u8]| {
    if let Ok(src) = std::str::from_utf8(data) {
        let (domain, problem) = src.split_once('\0').unwrap_or((src, src));
        let _ = ferroplan::parse_ppddl(domain, problem);
    }
});
