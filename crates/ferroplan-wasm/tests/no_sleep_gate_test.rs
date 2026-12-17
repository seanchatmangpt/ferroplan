//! No-sleep gate for ferroplan-wasm (W18 [sleep-wasi]).
//!
//! Real file-walking gate: every `thread::sleep` occurrence under
//! `crates/ferroplan-wasm/src/**/*.rs` must carry an adjacent
//! `SLEEP-CLASS: <class>` annotation (within 3 lines above or below)
//! naming a class from the closed 5-class set declared in
//! `crates/ferroplan-wasm/docs/no-sleep-doctrine.md`. Violations fail
//! with file:line. Non-vacuity is structural: the real-tree leg asserts
//! the scan saw at least one source file, and positive-control legs feed
//! the same scan real temp files on disk — an unclassified site must be
//! refused and named, a classified site accepted, and an out-of-set
//! class refused. A gate that scans nothing is vacuous and fails.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU32, Ordering};

/// Closed 5-class set (see docs/no-sleep-doctrine.md; adapted from smalt
/// docs/NO_SLEEP_DOCTRINE.md). Any class outside this set is a violation.
const SLEEP_CLASSES: [&str; 5] = [
    "SCHEDULING",
    "POLL-STEP",
    "SIGNALABLE-PENDING-REDESIGN",
    "TIME-ADVANCE",
    "CONTRACT",
];

/// Adjacency window: an annotation within this many lines above or below
/// the `thread::sleep` line classifies it.
const ADJACENT_LINES: usize = 3;

/// Monotonic counter so fixture roots never collide across tests.
static FIXTURE_SEQ: AtomicU32 = AtomicU32::new(0);

/// Fresh temp root for a fixture (a real file on disk; Chicago
/// discipline: the gate is exercised against bytes on a filesystem).
fn fixture_root(tag: &str) -> PathBuf {
    let n = FIXTURE_SEQ.fetch_add(1, Ordering::Relaxed);
    let dir = std::env::temp_dir().join(format!(
        "ferroplan-wasm-no-sleep-gate-{}-{tag}-{n}",
        std::process::id()
    ));
    fs::create_dir_all(&dir).expect("fixture root must create");
    dir
}

/// Write a fixture file at `rel` under `root`, creating parents.
fn write_fixture(root: &Path, rel: &str, body: &str) -> PathBuf {
    let path = root.join(rel);
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).expect("fixture parent dir must create");
    }
    fs::write(&path, body).expect("fixture file must write");
    path
}

/// One scan: how many `.rs` files were actually read, and the violations
/// found. Violations always name file:line — fail-closed, never silent.
struct ScanReport {
    files_scanned: usize,
    violations: Vec<String>,
}

/// Walk `root` recursively for `*.rs` files and classify every
/// `thread::sleep` occurrence. An unreadable file is a violation, not a
/// skip.
fn scan_tree(root: &Path) -> ScanReport {
    let mut files = Vec::new();
    let mut violations = Vec::new();
    collect_rs_files(root, &mut files, &mut violations);
    for path in &files {
        match fs::read_to_string(path) {
            Ok(text) => violations.extend(scan_text(path, &text)),
            Err(err) => violations.push(format!(
                "{}: unreadable ({err}) — fail-closed, never a silent skip",
                path.display()
            )),
        }
    }
    ScanReport {
        files_scanned: files.len(),
        violations,
    }
}

/// Recursive `*.rs` walk. A directory that cannot be read produces a
/// violation (fail-closed) so a broken walk cannot pass silently.
fn collect_rs_files(dir: &Path, out: &mut Vec<PathBuf>, violations: &mut Vec<String>) {
    let entries = match fs::read_dir(dir) {
        Ok(entries) => entries,
        Err(err) => {
            violations.push(format!(
                "{}: unreadable directory ({err}) — fail-closed walk",
                dir.display()
            ));
            return;
        }
    };
    for entry in entries {
        let entry = match entry {
            Ok(entry) => entry,
            Err(err) => {
                violations.push(format!(
                    "{}: unreadable directory entry ({err}) — fail-closed walk",
                    dir.display()
                ));
                continue;
            }
        };
        let path = entry.path();
        if path.is_dir() {
            collect_rs_files(&path, out, violations);
        } else if path.extension().is_some_and(|ext| ext == "rs") {
            out.push(path);
        }
    }
}

/// Classify every `thread::sleep` line in `text`.
fn scan_text(path: &Path, text: &str) -> Vec<String> {
    let lines: Vec<&str> = text.lines().collect();
    let mut violations = Vec::new();
    for (idx, line) in lines.iter().enumerate() {
        if !line.contains("thread::sleep") {
            continue;
        }
        match adjacent_class(&lines, idx) {
            Some(class) if SLEEP_CLASSES.contains(&class.as_str()) => {}
            Some(class) => violations.push(format!(
                "{}:{}: SLEEP-CLASS '{class}' is outside the closed set \
                 (SCHEDULING | POLL-STEP | SIGNALABLE-PENDING-REDESIGN | \
                 TIME-ADVANCE | CONTRACT)",
                path.display(),
                idx + 1
            )),
            None => violations.push(format!(
                "{}:{}: thread::sleep with no adjacent SLEEP-CLASS \
                 annotation within {ADJACENT_LINES} lines",
                path.display(),
                idx + 1
            )),
        }
    }
    violations
}

/// The class token from the nearest `SLEEP-CLASS:` line within
/// `ADJACENT_LINES` of `idx` (above or below), if any.
fn adjacent_class(lines: &[&str], idx: usize) -> Option<String> {
    let lo = idx.saturating_sub(ADJACENT_LINES);
    let hi = (idx + ADJACENT_LINES).min(lines.len().saturating_sub(1));
    for window in lo..=hi {
        if let Some(class) = class_token(lines[window]) {
            return Some(class);
        }
    }
    None
}

/// Parse `SLEEP-CLASS: <TOKEN>` out of one line, if present.
fn class_token(line: &str) -> Option<String> {
    let marker = "SLEEP-CLASS:";
    let start = line.find(marker)? + marker.len();
    let rest = line[start..].trim();
    let token: String = rest
        .chars()
        .take_while(|ch| ch.is_ascii_alphanumeric() || *ch == '-' || *ch == '_')
        .collect();
    if token.is_empty() {
        None
    } else {
        Some(token)
    }
}

#[test]
fn no_sleep_gate_real_tree_every_sleep_site_is_classified() {
    let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let report = scan_tree(&src);
    assert!(
        report.files_scanned >= 1,
        "gate scanned {} .rs files under {} — a gate that scans nothing \
         is vacuous and must fail",
        report.files_scanned,
        src.display()
    );
    assert!(
        report.violations.is_empty(),
        "unclassified thread::sleep sites under {}:\n{}",
        src.display(),
        report.violations.join("\n")
    );
}

#[test]
fn gate_positive_control_unclassified_site_is_refused_and_named() {
    let root = fixture_root("unclassified");
    let path = write_fixture(
        &root,
        "nested/inner.rs",
        &[
            "fn hot_loop() {",
            "    // spin-wait pacing",
            "    std::thread::sleep(Duration::from_millis(5));",
            "}",
            "",
        ]
        .join("\n"),
    );
    let report = scan_tree(&root);
    assert_eq!(
        report.files_scanned, 1,
        "fixture walk must see exactly the one real file"
    );
    assert_eq!(
        report.violations.len(),
        1,
        "the gate must refuse exactly the unclassified site; got: {:?}",
        report.violations
    );
    let expected = format!("{}:3", path.display());
    assert!(
        report.violations[0].contains(expected.as_str()),
        "refusal must name file:line (wanted {expected}); got: {}",
        report.violations[0]
    );
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn gate_positive_control_classified_site_is_accepted() {
    let root = fixture_root("classified");
    write_fixture(
        &root,
        "paced.rs",
        &[
            "fn paced() {",
            "    // SLEEP-CLASS: SCHEDULING — the runtime owns time",
            "    std::thread::sleep(Duration::from_millis(5));",
            "}",
            "",
        ]
        .join("\n"),
    );
    let report = scan_tree(&root);
    assert!(
        report.violations.is_empty(),
        "an in-set-classified site must be accepted; got: {:?}",
        report.violations
    );
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn gate_positive_control_out_of_set_class_is_refused() {
    let root = fixture_root("out-of-set");
    write_fixture(
        &root,
        "bogus.rs",
        &[
            "fn bogus() {",
            "    // SLEEP-CLASS: HOPE-IT-CONVERGES",
            "    std::thread::sleep(Duration::from_millis(5));",
            "}",
            "",
        ]
        .join("\n"),
    );
    let report = scan_tree(&root);
    assert_eq!(
        report.violations.len(),
        1,
        "the gate must refuse an out-of-set class; got: {:?}",
        report.violations
    );
    assert!(
        report.violations[0].contains("outside the closed set"),
        "refusal must name the closed-set breach; got: {}",
        report.violations[0]
    );
    assert!(
        report.violations[0].contains("HOPE-IT-CONVERGES"),
        "refusal must echo the bad token; got: {}",
        report.violations[0]
    );
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn doctrine_doc_declares_the_closed_class_set() {
    let doc_path = Path::new(env!("CARGO_MANIFEST_DIR")).join("docs/no-sleep-doctrine.md");
    let doc = fs::read_to_string(&doc_path).expect("doctrine doc must exist beside the gate");
    for class in SLEEP_CLASSES {
        assert!(
            doc.contains(class),
            "docs/no-sleep-doctrine.md must name closed-set class {class}"
        );
    }
}
