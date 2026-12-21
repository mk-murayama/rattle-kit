# Gate · 256 single-use tickets

A complete [Rattle program](gate.rt) for a staffed check-in desk. A trusted operator marks tickets as used. The [bitmap module](bitmap.rt) needs 32 bytes for 256 flags. The entire program-owned account takes **88 bytes** including the discriminator, operator address and two counters.

| Ticket | Word | Bit | Mask |
| ---: | ---: | ---: | --- |
| 0 | 0 | 0 | `0x01` |
| 63 | 0 | 63 | `0x8000000000000000` |
| 64 | 1 | 0 | `0x01` |
| 255 | 3 | 63 | `0x8000000000000000` |

### Run locally

From the kit root, follow the [full setup](../README.md#verify-the-kit) and run `./verify.sh`. To run this example alone from the root, use the following.

```sh
rattlec build gate/gate.rt --strict -o gate.so --idl gate/gate.json
PYTHONPATH=wire python3 gate/test_gate.py
```

The [test](test_gate.py) creates ephemeral keypairs and a rent-exempt, zeroed, program-owned account in LiteSVM. It opens the gate, shuffles all 256 tickets and scans each twice. Every successful scan must emit the right event and match a Python set down to the last stored bit. Every failure must leave the gate unchanged. The peak successful scan in this sample consumed 649 CU.

### Instruction contract

1. Prepare a fresh 88-byte account owned by the program. In a real client create and initialize it atomically. The fixture provisions this directly in the VM.
2. Send `open(capacity)` with the signing operator followed by the writable signing gate. Capacity ranges from 1 to 256. The operator key is stored permanently.
3. Send `scan(ticket)` with that signing operator followed by the writable gate. The ticket is zero-based. The dispatcher checks the stored operator through `#[has_one(authority)]`.
4. For a successful transaction, read the `Admitted` event with the gate address, ticket and remaining count.

The same ticket can be used at a different gate. Clients must pin their expected program and gate addresses. A trusted operator verifies the attendee off chain. The program authenticates the operator and tracks use. It cannot establish ticket ownership, keep ticket numbers secret or prevent an operator from admitting the wrong person. Each gate is permanent and has no reset, transfer or close instruction.

### Inspect without a VM

From the kit root, try the [Wire](../wire/) CLI. The synthetic event uses a zero address for illustration.

```sh
python3 wire/rattle_wire.py gate/gate.json encode scan '{"ticket":42}'
python3 wire/rattle_wire.py gate/gate.json error 6002
python3 wire/rattle_wire.py gate/gate.json event 'KHWGwP0F9/MAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACoAAAAAAAAABQAAAAAAAAA='
```

Expect `012a00000000000000`, `AlreadyAdmitted`, and an event reporting ticket 42 with five places remaining.
