# A1 v6 package provenance

A proposal for owner approval, derived from the adopted [v5 package](../a1-plan-v5/PROVENANCE.md).
The v5 manifest it starts from has SHA-256
`e8081d76ec4b50b21fa3f448cd3a64e5747ce02a336b3121751b8fbf0010efbb`.
[SHA256SUMS](SHA256SUMS) lists the 72 v6 files as committed. Its SHA-256 is
`5dd5e0a653541d9dc3a03be7f4eaa535d90e2e2cfd6c1484c8b74247ab9944a0`.

The 72 files are the 70 of v5, with `a1-plan-v5.md` renamed to `a1-plan-v6.md`, the new
[CHANGES.md](CHANGES.md) and the new [one-page.html](one-page.html). The page is generated from the
v5 and v6 Markdown. Without its green text it reads as v5 and without its red text as v6. When the
Markdown changes, the page must be built again. 4 files are byte-identical to v5.

The Ukrainian in the new extra-practice sections uses only word forms already present in the
same lesson’s v5 specification. The [form receipts](ukrainian-checks.md) therefore still apply.

Run `sha256sum --check SHA256SUMS` here to check the committed files.
