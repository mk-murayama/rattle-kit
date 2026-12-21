"""Exercise a complete gate lifecycle with real signed transactions in LiteSVM."""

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

codec = Codec(json.loads(Path(__file__).with_name("gate.json").read_text()))
vm = LiteSVM().with_transaction_history(0)
program = Pubkey.new_unique()
vm.add_program_from_file(program, "gate.so")
payer, operator, gate, other = [Keypair() for _ in range(4)]
vm.airdrop(payer.pubkey(), 10**10)
size = 8 + codec.accounts["Gate"]["size"]
vm.set_account(
    gate.pubkey(),
    Account(vm.minimum_balance_for_rent_exemption(size), bytes(size), program),
)


def data():
    return vm.get_account(gate.pubkey()).data


def call(
    name,
    number,
    *,
    error=None,
    authority=operator,
    sign=True,
    writable=True,
    sign_gate=None,
):
    previous = data()
    opening = name == "open"
    if sign_gate is None:
        sign_gate = opening
    accounts = [
        AccountMeta(authority.pubkey(), sign, False),
        AccountMeta(gate.pubkey(), sign_gate, writable),
    ]
    signers = [payer]
    if sign:
        signers.append(authority)
    if sign_gate:
        signers.append(gate)
    raw = codec.encode(name, {"capacity" if opening else "ticket": number})
    ix = Instruction(program, raw, accounts)
    tx = Transaction.new_signed_with_payer(
        [ix], payer.pubkey(), signers, vm.latest_blockhash()
    )
    out = vm.send_transaction(tx)
    if error is not None:
        assert isinstance(out, FailedTransactionMetadata), out
        assert f"Custom({error})" in str(out.err()), out
        assert data() == previous, "failed call changed gate"
        return
    assert not isinstance(out, FailedTransactionMetadata), out
    if not opening:
        events = [
            codec.event(line)
            for line in out.logs()
            if line.startswith("Program data: ")
        ]
        assert events == [
            {
                "name": "Admitted",
                "fields": {
                    "gate": str(gate.pubkey()),
                    "ticket": number,
                    "remaining": 256 - len(seen),
                },
            }
        ], events
    state = codec.account("Gate", data())
    assert state["authority"] == str(operator.pubkey())
    assert state["capacity"] == 256 and state["admitted"] == len(seen)
    assert state["seen"]["words"] == [
        sum(1 << (n % 64) for n in seen if n // 64 == i) for i in range(4)
    ]
    return out.compute_units_consumed()


seen = set()
call("open", 256, sign_gate=False, error=2002)
call("open", 0, error=6000)
call("open", 257, error=6000)
call("open", 256)
call("open", 256, error=2014)
call("scan", 0, authority=other, error=2017)
call("scan", 0, sign=False, error=2002)
call("scan", 0, writable=False, error=2003)
call("scan", 256, error=6001)
call("scan", 2**64 - 1, error=6001)
tickets = list(range(256))
Random(42).shuffle(tickets)
peak = 0
for ticket in tickets:
    seen.add(ticket)
    peak = max(peak, call("scan", ticket))
    call("scan", ticket, error=6002)
print(f"256 events verified and 256 repeat scans rejected. Peak scan cost {peak} CU.")
