// A WASI guest for pool.spock's `runtime = wasm` tests. The built-in host seeds
// `random_get` and sets SPOCK_STEPS; the guest writes one trace line per step.
// Build: mkdir -p build && rustc --edition 2024 --target wasm32-wasip1 -O wasm/pool.rs -o build/pool.wasm
use std::env;

#[link(wasm_import_module = "wasi_snapshot_preview1")]
unsafe extern "C" {
    fn random_get(buf: *mut u8, buf_len: usize) -> u16;
}

fn coin() -> bool {
    let mut b = [0u8; 1];
    unsafe { random_get(b.as_mut_ptr(), 1) };
    b[0] % 2 == 0
}

fn main() {
    let steps: usize = env::var("SPOCK_STEPS")
        .ok()
        .and_then(|s| s.parse().ok())
        .unwrap_or(12);
    let leak = env::args().any(|a| a == "--bug-leak");
    let (mut free, mut held) = (2i64, 0i64);
    println!(r#"{{"state":{{"free":{free},"held":{held}}}}}"#);
    for _ in 0..steps {
        let action = if coin() {
            if free == 0 {
                continue;
            }
            free -= 1;
            held += 1;
            "reserve"
        } else {
            if held == 0 {
                continue;
            }
            held -= 1;
            if !leak {
                free += 1;
            }
            "release"
        };
        println!(r#"{{"action":"State::{action}","state":{{"free":{free},"held":{held}}}}}"#);
    }
}
