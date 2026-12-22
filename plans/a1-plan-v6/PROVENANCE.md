# A1 v6 package provenance

A proposal for owner approval, derived from the adopted [v5 package](../a1-plan-v5/PROVENANCE.md).
The v5 manifest it starts from has SHA-256
`e8081d76ec4b50b21fa3f448cd3a64e5747ce02a336b3121751b8fbf0010efbb`.
[SHA256SUMS](SHA256SUMS) lists the 71 v6 files as committed. Its SHA-256 is
`1f3a2732e907fd536915253d12635393d6c19108462b8f84c4e7cff37b77f612`.

The 71 files are the 70 of v5, with `a1-plan-v5.md` renamed to `a1-plan-v6.md`, and the new
[CHANGES.md](CHANGES.md). That list names every changed file and the reason. 4 files are
byte-identical to v5.

The Ukrainian in the new extra-practice sections uses only word forms already present in the
same lesson’s v5 specification. The [form receipts](ukrainian-checks.md) therefore still apply.

Run `sha256sum --check SHA256SUMS` here to check the committed files.
