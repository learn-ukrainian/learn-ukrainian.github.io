# Atlas project site: canonical files

The `learn-ukrainian/atlas` repository publishes only the Atlas runtime data tree at
`https://learn-ukrainian.github.io/atlas/` (site split design v10, §4). Its workflow is
maintained here and copied there unchanged.

| Atlas repository path | Canonical source in this repository |
| --- | --- |
| `.github/workflows/deploy.yml` | `deploy/atlas-site/deploy.yml` |
| `scripts/atlas_settlement.py` | `scripts/deploy/atlas_settlement.py` |
| `atlas-vendor.json` | written when the two files above are copied: `{"source_repo": "learn-ukrainian/learn-ukrainian.github.io", "source_sha": "<commit they were copied from>"}` |
| `atlas-pin.json` | the Atlas pin: `{source_repo, source_sha, asset_id, asset_sha256, data_version, manifest_sha256}` |

`verify` fails when either copied file differs from its canonical file at the commit
`atlas-vendor.json` names (provenance). On push and on dispatched deploys, it also
fails when they differ from this repository's `main` (currency). Pull requests only
report the currency check. The same stamp chooses the source commit whose tools
`verify`, `deploy`, `settle` and `drill` run: the closed-world verifier and
`check_site_size.py`. The pin chooses the data.

Nothing uploads or deploys unless the repository variable `ATLAS_PUBLISH` is `true`.
Repository settings, environments, the ruleset, CODEOWNERS and that variable are
operator actions (design §9). The cutover and recovery procedures are in the Atlas site
runbook (U5).
