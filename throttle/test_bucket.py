"""Compare the compiled bucket with exact integer arithmetic and a VM clock."""

import json
from pathlib import Path
from random import Random

from rattle_wire import Codec
from solders.account import Account
from solders.instruction import AccountMeta, Instruction
from solders.keypair import Keypair
from solders.litesvm import LiteSVM
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.transaction_metadata import FailedTransactionMetadata

if not __debug__:
    raise RuntimeError("Run without -O")

codec = Codec(json.loads(Path(__file__).with_name("demo.json").read_text()))
vm = LiteSVM().with_transaction_history(0)
program = Pubkey.new_unique()
vm.add_program_from_file(program, "bucket.so")
payer, quota, other = [Keypair() for _ in range(3)]
vm.airdrop(payer.pubkey(), 10**10)
size = 8 + codec.accounts["Quota"]["size"]
vm.set_account(
    quota.pubkey(),
    Account(vm.minimum_balance_for_rent_exemption(size), bytes(size), program),
)


def send(name, args, *, error=None, authority=payer):
    accounts = []
    signers = [payer]
    if name != "simulate":
        opening = name == "create"
        accounts = [
            AccountMeta(authority.pubkey(), True, False),
            AccountMeta(quota.pubkey(), opening, True),
        ]
        if opening:
            signers.append(quota)
        if authority != payer:
            signers.append(authority)
    raw = codec.encode(name, args)
    ix = Instruction(program, raw, accounts)
    tx = Transaction.new_signed_with_payer(
        [ix], payer.pubkey(), signers, vm.latest_blockhash()
    )
    old = vm.get_account(quota.pubkey()).data
    out = vm.send_transaction(tx)
    data = vm.get_account(quota.pubkey()).data
    if error is not None:
        assert isinstance(out, FailedTransactionMetadata) and f"Custom({error})" in str(
            out.err()
        ), out
        assert data == old
        return
    assert not isinstance(out, FailedTransactionMetadata), out
    if name == "simulate":
        assert data == old
        return [s for s in out.logs() if s.startswith("Program log: ")]
    state = codec.account("Quota", data)
    return state["balance"], state["last"]


vm.warp_to_slot(100)
send("create", {"capacity": 0, "rate": 2}, error=6000)
assert send("create", {"capacity": 10, "rate": 2}) == (10, 100)
send("charge", {"cost": 1}, authority=other, error=2017)
assert send("charge", {"cost": 8}) == (2, 100)
send("charge", {"cost": 3}, error=6001)
vm.warp_to_slot(101)
send("charge", {"cost": 5}, error=6001)
vm.warp_to_slot(102)
assert send("charge", {"cost": 6}) == (0, 102)
vm.warp_to_slot(500)
assert send("charge", {"cost": 10}) == (0, 500)
send("charge", {"cost": 0}, error=6001)


def check(balance, last, now, capacity, rate, cost):
    args = {
        "balance": balance,
        "last": last,
        "now": now,
        "capacity": capacity,
        "rate": rate,
        "cost": cost,
    }
    valid = balance <= capacity and 0 < cost <= capacity
    available = min(capacity, balance + (now - last) * rate)
    ok = valid and now >= last and cost <= available
    reachable = valid and (cost <= balance or rate > 0)
    wait = -(-(cost - balance) // rate) if reachable and cost > balance else 0
    expected = [int(ok), available - cost if ok else 0, int(reachable), wait, 0]
    got = send("simulate", args)
    assert got == ["Program log: " + ", ".join(map(hex, expected))], (
        args,
        expected,
        got,
    )


maximum = 2**64 - 1
rng = Random(325)
for balance in [0, 1, maximum - 1, maximum]:
    for rate in [0, 1, 2, maximum]:
        for cost in [0, 1, maximum]:
            check(balance, 0, maximum, maximum, rate, cost)
            check(balance, 1, 0, maximum, rate, cost)
for _ in range(1000):
    capacity = rng.randint(1, maximum)
    check(
        rng.randint(0, capacity + 1),
        1,
        rng.randint(1, 10),
        capacity,
        rng.choice([0, 1, rng.getrandbits(64)]),
        rng.randint(1, capacity),
    )
check(11, 0, 1, 10, 2, 1)
check(10, 0, 1, 10, 2, 11)
print("1,098 bucket vectors and 10 clock-driven account calls passed")
