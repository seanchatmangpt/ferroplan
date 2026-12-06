//! L18 / R2-02: the WASI ABI caps host-supplied `len`.
//!
//! `wasi_abi` only exists on `wasm32-wasip1`, so the real-call tests are gated
//! to that target (run under a wasi runner, e.g. wasmtime). The source-pin
//! test runs on every target and keeps the cap from being silently removed.

const SRC: &str = include_str!("../src/wasi_abi.rs");

#[test]
fn abi_source_pins_the_length_cap_on_both_entry_points() {
    assert!(SRC.contains("pub const FP_MAX_REQUEST_BYTES: usize = WASI_JSON_FIELD_BYTES;"));
    assert!(SRC.contains("len == 0 || len > FP_MAX_REQUEST_BYTES"));
    assert!(SRC.contains("let oversize = len > FP_MAX_REQUEST_BYTES;"));
    assert!(SRC.contains("FP_LIMIT_INPUT_CODE"));
}

#[cfg(all(target_arch = "wasm32", target_os = "wasi"))]
mod wasi_calls {
    use ferroplan_wasm::wasi_abi::{fp_alloc, fp_call, fp_dealloc, FP_MAX_REQUEST_BYTES};

    fn read_response(packed: u64) -> serde_json::Value {
        let ptr = (packed >> 32) as usize as *mut u8;
        let len = (packed & 0xFFFF_FFFF) as usize;
        let bytes = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
        unsafe { fp_dealloc(ptr, len) };
        serde_json::from_slice(&bytes).expect("response must be JSON")
    }

    #[test]
    fn alloc_above_cap_returns_null() {
        assert!(fp_alloc(FP_MAX_REQUEST_BYTES + 1).is_null());
        assert!(fp_alloc(usize::MAX).is_null());
        assert!(fp_alloc(0).is_null());
    }

    #[test]
    fn alloc_at_cap_is_not_refused() {
        let p = fp_alloc(FP_MAX_REQUEST_BYTES);
        assert!(!p.is_null());
        unsafe { fp_dealloc(p, FP_MAX_REQUEST_BYTES) };
    }

    #[test]
    fn call_with_oversized_len_returns_typed_error_without_reading_ptr() {
        // Dangling-but-nonnull ptr: must never be dereferenced.
        let bogus = 8usize as *mut u8;
        let resp = read_response(unsafe { fp_call(bogus, FP_MAX_REQUEST_BYTES + 1) });
        assert_eq!(resp["error"]["code"], "FP_LIMIT_INPUT");
        let resp = read_response(unsafe { fp_call(bogus, usize::MAX) });
        assert_eq!(resp["error"]["code"], "FP_LIMIT_INPUT");
    }

    #[test]
    fn call_with_in_bounds_request_still_works() {
        let req = br#"{"op":"version"}"#;
        let p = fp_alloc(req.len());
        assert!(!p.is_null());
        unsafe { std::ptr::copy_nonoverlapping(req.as_ptr(), p, req.len()) };
        let resp = read_response(unsafe { fp_call(p, req.len()) });
        assert!(resp["version"].is_string());
    }
}
