# Throttle · slot-based token bucket

Limit bursts in a Solana program with two [Rattle functions](bucket.rt). Credits are abstract units. No SPL tokens move. Time comes from the Solana clock in [the demo](demo.rt).

### A ten-credit bucket

Start at slot 100 with ten credits and refill two per slot.

| Slot | Cost | Available before charge | Result | Stored balance, slot |
| ---: | ---: | ---: | --- | --- |
| 100 | 8 | 10 | Accept | 2, 100 |
| 100 | 3 | 2 | Deny | 2, 100 |
| 101 | 5 | 4 | Deny | 2, 100 |
| 102 | 6 | 6 | Accept | 0, 102 |
| 500 | 10 | 10 | Accept | 0, 500 |

After a denial, the next attempt can still use every slot since the last successful charge. After a long idle period the bucket tops out at capacity.

### Integrate

Copy `bucket.rt` next to your program, declare `mod bucket;` and use unsigned 64-bit base units.

- `spend(balance, last, now, capacity, rate, cost)` returns the remaining balance on success. Write that balance and the current slot together, in the same transaction as the protected action. Leave both values unchanged on `None`. The refill uses a 128-bit product and caps it before addition.
- `wait_slots(balance, capacity, rate, cost)` returns the number of **additional** slots needed from the supplied balance. Pass the current balance, or measure the result from the slot of a stored checkpoint. The result is a duration. Check for overflow before adding it to an absolute slot.

Invalid inputs include a zero cost, cost or balance above capacity, and a clock moving backwards for `spend`. A zero rate permits spending existing credits. Waiting for more credits at zero rate returns `None`. Slots have variable wall-clock duration. The rate is an integer per slot.

### Try it

From the repository root with the [full toolchain](../README.md#verify-the-kit), run the following.

```sh
rattlec build throttle/demo.rt --strict -o bucket.so --idl throttle/demo.json
PYTHONPATH=wire python3 throttle/test_bucket.py
```

The test runs 1,098 arithmetic vectors and ten stateful calls, including a wrong signer and a denial between two successful charges. It advances the VM clock through the table above.

The demo creates a full bucket on an existing zeroed, program-owned 72-byte account. Both the authority and the new account sign. Subsequent charges require the stored authority. The separate `simulate` instruction is a pure calculator. It logs spend success, remaining credits, wait availability, wait duration from the supplied balance and zero.

A user can create multiple independent buckets. To enforce a quota for a specific resource, bind the expected account to that resource in your own program and fix the allowed capacity, refill and cost there. Never use the caller's choice of bucket as a global limit.
