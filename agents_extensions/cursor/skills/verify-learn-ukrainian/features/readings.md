# Readings

The earlier reading pages were retired with the old folklore course (#13928, #14078). `/readings/` renders a short bilingual notice stating that the primary-source anthology (Хрестоматія) is being rebuilt from verified Ukrainian editions, and every retired `/readings/<slug>/` address redirects to `/readings/`.

## Sub-features

- `readings-landing` loads `/readings/` with the rebuild notice (`readings.subtitle` and `readings.intro` via Chrome Locale Runtime) and zero legacy reading cards.
- `readings-redirects` answers every retired `/readings/<slug>/` path with a meta-refresh redirect to `/readings/`.

## How to get to it (user POV)

- Open `/readings/` directly or follow a retired `/readings/<slug>/` bookmark.

## Driving it with route smoke

Preconditions:

- Preview is healthy (`doctor.sh` OK). `source` the `env.sh` path launch printed, so `$LU_VERIFY_BASE_URL` and `$LU_VERIFY_EVIDENCE_DIR` are set.
- Site built with shell mode.
- This recipe uses curl because `bin/drive-routes.sh` does not request `/readings/`.

- **Open the rebuild notice.** Run `code="$(curl -sS -o "$LU_VERIFY_EVIDENCE_DIR/route-_readings_.txt" -w '%{http_code}' --max-time 20 "$LU_VERIFY_BASE_URL/readings/")" && test "$code" = 200 && grep -F -q 'readings-intro' "$LU_VERIFY_EVIDENCE_DIR/route-_readings_.txt" && ! grep -F -q 'data-reading' "$LU_VERIFY_EVIDENCE_DIR/route-_readings_.txt"`. Observable: exit `0`.
- **Preview unavailable.** Unmet precondition: `$LU_VERIFY_BASE_URL` is unset, or `doctor.sh` is not OK. Record `SKIP` with that precondition. Do not start another server and do not report the route as driven.

## Gotchas

- `bin/drive-routes.sh` does not request `/readings/`. A green `drive-routes OK` is not readings proof.
- `drive-playwright.sh readings` is not a drive. Do not add a Playwright spec in the change that only extends this map.
- Shell build is enough. Do not treat a missing Atlas release download as a readings failure.
