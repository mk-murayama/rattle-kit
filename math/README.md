# Rattle Math

**Split 10 tokens three ways without losing the last token.** A single [Rattle](https://rattlesolana.xyz/) module for Solana programs. Seven integer helpers, no imports, no floating point.

```rust
mod math;

fn entrypoint() -> u64 {
    let alice = math::portion(10, 0, 1, 3).unwrap(); // 3
    let bob   = math::portion(10, 1, 2, 3).unwrap(); // 3
    let carol = math::portion(10, 2, 3, 3).unwrap(); // 4
    if alice + bob + carol == 10 { 0 } else { 1 }
}
```

Copy [math.rt](math.rt) next to your program and keep the MIT notice. Compile the example above as `main.rt` with `rattlec build main.rt --require-proofs -o main.so`. Use `if let Some(value) = ...` for untrusted inputs as in [demo.rt](demo.rt).

### Choose the rounding rule

All arguments are unsigned 64-bit integers. Products widen to 128 bits before division. The first five functions return `Option<u64>`. Invalid inputs and rounded results above `u64::MAX` yield `None`.

| Call | Result |
| --- | --- |
| `mul_div_floor(7, 3, 2)` | 10. Divisor must be positive. |
| `mul_div_ceil(7, 3, 2)` | 11. Same domain, rounds up. |
| `portion(total, left, right, weight)` | Difference of floored cumulative shares. Requires 0 ≤ left ≤ right ≤ weight and weight > 0. |
| `vested(100, 10, 15, 30, now)` | 0 before 15, 25 at 15, 100 from 30. Requires start < end and start ≤ cliff ≤ end. |
| `min_out(101, 50)` | 101. Losing one unit exceeds 50 basis points. Accepts 0 through 10,000 bps. |
| `available(earned, claimed)` | Plain u64. Subtracts with a floor of zero. |
| `isqrt(n)` | Plain u64. Largest k with k² ≤ n, in 32 binary search steps. |

Use a fixed recipient order and contiguous cumulative boundaries from zero through the total weight. Interior terms cancel, leaving exactly the original total. Ordering affects who gets each rounding unit. For vesting, supply a trusted clock and validate stored claims separately. The zero floor can hide an inconsistent claim history.

### Reproduce the checks

With Rust, Git and Python 3.12 on Linux, run from the math directory.

```sh
cargo install --locked --git https://github.com/RattleSolana/rattlec --rev eee9c6df9c64ac21383cff5d95dbcc9b195991e5 rattlec
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
rattlec build demo.rt --require-proofs -o demo.so --idl demo.json
python test_vm.py
```

[The local VM test](test_vm.py) signs ephemeral transactions and compares the compiled program with Python integers. It covers 5,154 math cases and four dispatcher failures. No RPC, wallet or deployment. The six demo instructions take a signing viewer and log the result in the first word. Error 6000 means invalid input or overflow.

| Demo tag | 0 floor | 1 ceil | 2 split | 3 unlock | 4 limit | 5 root |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Peak observed CU on success | 465 | 481 | 609 | 522 | 446 | 1,161 |

These measurements include dispatch on the pinned toolchain. They are sample maxima. Z3 checks eight source obligations for `available` and the private `midpoint` helper only. Other routines and compiled code rely on tests. This independent library has no security audit. Review and test in your program before handling funds.
