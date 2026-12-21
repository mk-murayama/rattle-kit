# Rattle Kit

**Build and debug Solana programs in [Rattle](https://rattlesolana.xyz/).** Split token amounts exactly, trace instruction bytes and check an upgrade against the previous program interface. All examples run locally without a wallet or RPC.

[Download the offline viewer](https://github.com/mk-murayama/rattle-diff/raw/refs/heads/main/rattle-diff.html) · [Download ZIP](https://github.com/mk-murayama/rattle-kit/archive/refs/heads/main.zip) · [Throttle](throttle/) · [Gate](gate/) · [Math](math/) · [Wire](https://github.com/mk-murayama/rattle-wire) · [Diff](https://github.com/mk-murayama/rattle-diff) · [Run the tests](#verify-the-kit)

| What are you working on? | Start here | Requirements |
| --- | --- | --- |
| Limiting bursts per Solana slot | [Throttle](throttle/) tracks credits and computes retry delays | Copy one [Rattle module](throttle/bucket.rt) |
| Tracking 256 one-time tickets in 32 bytes of flags | [Gate](gate/) combines a bitmap, typed accounts and events | Rattle and LiteSVM |
| Dividing 10 tokens among three people | [Math](math/) gives 3, 3 and 4 with cumulative integer shares | Copy one [Rattle module](math/math.rt) |
| Finding a malformed instruction | [Wire](https://github.com/mk-murayama/rattle-wire) maps byte offsets to argument names and decodes errors | Python 3.10+ |
| Reviewing a Solana program upgrade | [Diff](https://github.com/mk-murayama/rattle-diff) catches changed signer flags, argument types and account layouts | Browser or Node 22+ |

## Standalone tools

[**Rattle Wire 1.0**](https://github.com/mk-murayama/rattle-wire) builds unsigned Solana instructions from Python and reads typed accounts and events. [**Rattle Diff**](https://github.com/mk-murayama/rattle-diff) compares Rattle, modern Anchor or legacy Anchor interfaces and exports Markdown and JSON. Follow their repositories for new releases and issue reports.

This kit retains the original Wire and Diff snapshots for existing scripts, reproducible examples and offline tests. The commands below exercise those snapshots.

## Try an upgrade review

Open **rattle-diff.html** locally, or extract the ZIP and open **diff/index.html**. The built-in example compares two compiled versions of a small meter program. Try selecting *Breaking* and checking which account now needs a signature. Load your own native IDLs to compare a real change.

[![Rattle Diff showing a changed signer, argument width, account layout and a new instruction](diff/preview.png)](https://github.com/mk-murayama/rattle-diff)

## Inspect a transaction argument

Run from the repository root with Python. The sample comes from [route.rt](wire/examples/route.rt).

```sh
python3 wire/rattle_wire.py wire/examples/route.json inspect 07010000000200f4010000000000000100020000006869
```

```text
00000  tag                               07
00001  route.legs.length                 01000000
00005  route.legs[0].market              0200
00007  route.legs[0].amount              f401000000000000
00015  route.legs[0].buy                 01
00016  route.limit.present               00
00017  route.memo.length                 02000000
00021  route.memo                        6869
```

Change byte 15 from `01` to `02` to see the invalid boolean reported by name. [Wire](https://github.com/mk-murayama/rattle-wire) also encodes instructions from JSON.

## Use the same tools together

What does a 50 basis point tolerance permit on a quote of 101 base units? The [Rattle implementation](math/math.rt) rounds the minimum up to **101**. Accepting 100 would lose nearly 1%. Encode that exact call against the [demo program](math/demo.rt).

```sh
python3 wire/rattle_wire.py math/demo.json encode limit '{"quote":101,"bps":50}'
# 0465000000000000003200000000000000
```

## Verify the kit

```sh
git clone https://github.com/mk-murayama/rattle-kit.git
cd rattle-kit
./verify.sh --quick
```

The quick checks use only Python 3.10+ and Node 22+. The full run also compiles the examples, compares generated IDLs with the checked-in files, checks source contracts with Z3 and executes the resulting sBPF in LiteSVM. With Rust, Git and Python 3.12 installed on Linux, continue in the same directory.

```sh
cargo install --locked --git https://github.com/RattleSolana/rattlec --rev eee9c6df9c64ac21383cff5d95dbcc9b195991e5 rattlec
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r math/requirements.txt
./verify.sh
```

The kit targets the [native rattle/0.1 interface](https://github.com/RattleSolana/rattlec/blob/eee9c6df9c64ac21383cff5d95dbcc9b195991e5/docs/IDL.md). Only two math helpers carry source proofs. Test your own program and migration path before deploying. This independent project has no security audit.

If this saves you a debugging session, a GitHub star helps other Rattle developers find it.

[MIT](LICENSE) · [Report a reproducible issue](https://github.com/mk-murayama/rattle-kit/issues)
