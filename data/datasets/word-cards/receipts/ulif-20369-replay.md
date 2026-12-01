# ULIF 20369 diagnostic range replay

Removal authority was unbound. Both empty removal fixtures passed their
schemas. The assembler consumed the empty suppression fixture. The v3
specification recorded `removal_snapshots: null`, and the CLI returned `HELD`
in both runs.

The tracked range selection bound ULIF 20369 to card `wc_96p4nx83f894` and
official SUM-20 article 1957, sense 1. The recovered source capture reproduced
the selection's exact definition receipt digest. Each run produced one active
card with one asserted definition and 21 field holds. The range had zero unit
holds and the takedown report was empty.

| Input | File SHA-256 |
| --- | --- |
| `registry/atlas/word-card-scale-slice1.json` | `e043005f55f4c1297f0cd48c05dc2ad4d982e3db59befa606cd3e6bff86c1db0` |
| `registry/atlas/identity/registry.json` | `681be77e60edbe621ca68e680db2bffbbd9e99267b011fb0515e090fe8d8a06d` |
| `docs/sources/permissions-register.yaml` | `2c49040418459dc5bdef573b0d309e807173ddef10936337ee12b00efd0d4fe0` |
| Private Sources bundle | `65446f5c1d010556bebacac8b5a2e8ef7ecfe20786cc22fe2361aedcb2c9618a` |
| Empty overlay fixture | `ac59703c1de1d202a152515b48c598729ac8e8816baa145e48d8d89ddb5e044c` |
| Empty suppression fixture | `ac59703c1de1d202a152515b48c598729ac8e8816baa145e48d8d89ddb5e044c` |
| Private diagnostic v3 spec | `8fdefc2a16e65f67f2e901e9972af74c64a5a62047b0e0b3657328e4d4ffd86e` |

Two independent `word_card_assembly build-range` processes produced
byte-identical output trees. Two `word_card_certification` invocations on the
pinned private v3 spec produced byte-identical held receipts.

| Output | File SHA-256, both runs |
| --- | --- |
| `cards/wc_96p4nx83f894.json` | `4d1895264b7067449fe254699e1f3a5f1ff11d6754c0ab299b3fd548b5bbe520` |
| `receipts.json` | `054dd76d46acd01dfa0db7440d2c73d079d558e662c745bd9decff9af59d675b` |
| `ledger.json` | `be9f9f5c66aea0bef9c3df3bc9b3736bd6476bdcacc5c4e7c1db6c74eaa608d5` |
| `report.json` | `bada79bd71b2596401f1a6c102b15e1dd1fa67e4367519c7a68befdd3a137601` |
| `takedown.json` | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| Private v3 held receipt | `0f8ec0726bfcd55e77a8295c29a144c73efa302eefdd66b8ad612bca7e21355a` |

The canonical definition receipt SHA-256 is
`f212fa96e4cc2559aaf6d0a949b8fe49e612e4960803b5e9737afc07760a757d`.
The v3 receipt recorded `current_range_snapshot_authority_missing`,
`current_removal_authority_missing`, `range_prerequisites_not_steward_admitted`,
`missing_original50_receipt`, `missing_complete_data_receipt`,
`missing_mechanics_receipt`, and `missing_human_audit`.

The owner judgment packet is pending the steward's current removal bindings.
Those digests belong to the v3 input fingerprint that the owner decision will bind.
