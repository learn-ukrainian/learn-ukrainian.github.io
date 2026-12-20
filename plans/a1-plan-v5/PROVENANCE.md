# A1 v5 package provenance

The approved 70-file manifest had SHA-256
`341fdc1f094b36fc5ed71c7cb71b5262ed1ec86eac41dbcff99451bcb5940d16`.
[SHA256SUMS](SHA256SUMS) lists the same 70 files as committed. Its SHA-256 is
`e8081d76ec4b50b21fa3f448cd3a64e5747ce02a336b3121751b8fbf0010efbb`.

The repository whitespace hook removed one trailing ASCII space from each
“Reading strip” or “Conversation and short reading” heading and one from the
first recall item in L46 and L56. These 66 single spaces made no Markdown hard
breaks. All 64 specifications gave empty diffs with `git diff --no-index
--ignore-space-at-eol` against their approved originals. The six other documents
were byte-identical.

Run `sha256sum --check SHA256SUMS` here to check the committed files.
The package test in `tests/curriculum/test_a1_plan_package.py` restores only
those spaces in memory and verifies the original approved manifest digest.
