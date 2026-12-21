"""Run the compiled dispatcher in LiteSVM. No network or wallet needed."""

from itertools import pairwise
from math import isqrt
from random import Random
from struct import pack

from solders.instruction import AccountMeta, Instruction
from solders.keypair import Keypair
from solders.litesvm import LiteSVM
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.transaction_metadata import FailedTransactionMetadata

vm = LiteSVM().with_transaction_history(0)
payer = Keypair()
program = Pubkey.new_unique()
vm.add_program_from_file(program, "demo.so")
vm.airdrop(payer.pubkey(), 10**10)
viewer = AccountMeta(payer.pubkey(), True, False)


def invoke(data, accounts):
    ix = Instruction(program, data, accounts)
    tx = Transaction.new_signed_with_payer(
        [ix], payer.pubkey(), [payer], vm.latest_blockhash()
    )
    return vm.send_transaction(tx)


MAX = 2**64 - 1
rng = Random(314159)
count = 0
peak = [0] * 6


def failure(result, code):
    assert isinstance(result, FailedTransactionMetadata), result
    assert f"Custom({code})" in str(result.err()), result


def check(tag, args, expected):
    global count
    data = pack("<B" + "Q" * len(args), tag, *args)
    out = invoke(data, [viewer])
    count += 1
    if expected is None or expected > MAX:
        failure(out, 6000)
        return
    assert not isinstance(out, FailedTransactionMetadata), (tag, args, out)
    peak[tag] = max(peak[tag], out.compute_units_consumed())
    logs = [s for s in out.logs() if s.startswith("Program log:")]
    assert logs == [f"Program log: {expected:#x}, 0x0, 0x0, 0x0, 0x0"], (
        tag,
        args,
        expected,
        logs,
    )


def ratio(x, y, d):
    check(0, (x, y, d), x * y // d if d else None)
    check(1, (x, y, d), -(-x * y // d) if d else None)


if not __debug__:
    raise RuntimeError("Run without -O to enable assertions")

failure(invoke(b"\xff", [viewer]), 100)
failure(invoke(b"\x00", [viewer]), 101)
failure(invoke(pack("<BQ", 5, 1), []), 2000)
failure(
    invoke(pack("<BQ", 5, 1), [AccountMeta(Pubkey.new_unique(), False, False)]), 2002
)

edges = [0, 1, 2, 3, 2**32 - 1, 2**32, 2**63, MAX - 1, MAX]
for x in edges:
    for y in edges:
        for d in edges:
            ratio(x, y, d)
    check(5, (x,), isqrt(x))
    for bps in [0, 1, 50, 9999, 10000, 10001, MAX]:
        check(4, (x, bps), x - x * bps // 10000 if bps <= 10000 else None)

for interval in [(0, 0, 0), (2, 1, 3), (1, 4, 3)]:
    check(2, (10, *interval), None)
for schedule in [(1, 1, 1), (3, 3, 1), (1, 0, 3), (1, 4, 3)]:
    check(3, (10, *schedule, 2, 0), None)
for cliff in [10, 15, 20]:
    for now in range(9, 22):
        for claimed in [0, 5, MAX]:
            earned = 0 if now < cliff else min(17, 17 * (now - 10) // 10)
            check(3, (17, 10, cliff, 20, now, claimed), max(0, earned - claimed))

for _ in range(500):
    x, y, d = [rng.getrandbits(64) for _ in range(3)]
    ratio(x, y, d)
    check(5, (x,), isqrt(x))
    cuts = [0, *sorted([y, d]), MAX]
    paid = 0
    for left, right in pairwise(cuts):
        amount = x * right // MAX - x * left // MAX
        check(2, (x, left, right, MAX), amount)
        paid += amount
    assert paid == x
    check(3, (x, 0, 0, MAX, y, d), max(0, x * y // MAX - d))

print(f"{count} math cases and 4 dispatcher checks passed")
print("Peak observed CU per successful instruction, tags 0–5:", peak)
