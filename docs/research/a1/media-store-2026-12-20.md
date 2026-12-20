# A1 source audio store and manifest (2026-12-20)

Local storage of Anna Ohoiko's free A1 audio and Yabluko Elementary audition copies for [#14128](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14128). No plans or site code were changed. Audio files stay outside Git under `data/datasets/a1-media/`.

## Storage tier and verification

- **Path:** `data/datasets/a1-media/` (local attached volume under the primary repository `data/` directory, matching [storage-topology.md](../../runbooks/storage-topology.md)).
- **Backup coverage:** Selected `data/datasets/` because it is an allowlisted recovery root in `scripts/config/backup-allowlist.json` (optional keep; see [data-backup.md](../../runbooks/data-backup.md)). `data/media/` and `data/raw/` are not in the backup allowlist and would not be backed up.
- **Machine-readable manifest:** `data/datasets/a1-media/manifest.json` (per-file source page URL, download URL used, original referenced URLs, speaker/credit, licence note, `audition_only` flag, SHA-256, bytes, `ffprobe` duration, format, UTC download timestamp, `used_by` clips/lessons, and exact failure error).
- **Notices stored with media:** `data/datasets/a1-media/README.txt` and `data/datasets/a1-media/yabluko/AUDITION_ONLY.txt` (private audition copies only until UCU responds).
- **Size vs 5 GB cap:** Pre-download estimate for all non-YouTube sources was 1.329 GiB (1,426,469,834 bytes), well under the 5 GB limit. Stored total so far is **1.1287 GiB** (1,211,946,455 bytes; ~1.2 GiB on disk).
- **Integrity check:** Re-hashed every stored file against `manifest.json`: **423 / 423 verified, 0 missing, 0 SHA-256/byte mismatches, 0 orphan files, 0 `ffprobe` warnings, 0 missing durations**.
- **Formats preserved:** Originals kept without transcoding (direct: 274 MP3, 5 WAV; episodes: 116 MP3; Yabluko: 27 M4A, 1 MP3).

## Summary counts

| Group | Unique sources | Downloaded | Failed | Stored size | Stored duration | Status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Anna Ohoiko direct audio (`rocketcdn.me`) | 279 | 279 | 0 | 4.53 MiB | 320.1 s | Complete |
| Anna Ohoiko podcast episodes (ULP & FMU) | 116 | 116 | 0 | 1109.64 MiB | 26.87 h | Complete |
| Yabluko Elementary (13 SoundCloud playlists, **audition only**) | 119 | 28 | 91 | 41.63 MiB | 36.1 min | Partial (SoundCloud 403) |
| Anna Ohoiko YouTube videos | 40 | 0 | 40 | 0.00 MiB | 0.0 s | Blocked (bot gate) |
| **Total** | **554** | **423** | **131** | **1155.80 MiB (1.1287 GiB)** | — | **Partial** |

### Input file reconciliation

- [`plans/a1-plan-v4-clips.json`](../../../plans/a1-plan-v4-clips.json): **477 clips**, **288 unique URLs** (72 Buzzsprout MP3 URLs + 216 direct audio URLs). Local files cover **477 / 477 clips** (0 failed). Note: raw Buzzsprout MP3 URLs return HTTP 403 without the website player query/referer; resolving each to its Buzzsprout episode page URL with `client_source=buzzsprout_website` and the episode page `Referer` downloaded all 72/72 episodes.
- [`plans/a1-plan-v5/media-map.md`](../../../plans/a1-plan-v5/media-map.md): **477 lesson placements**, **318 unique lesson URLs** (179 direct audio + 99 ULP/FMU episode pages + 40 YouTube videos), plus **13 SoundCloud playlists** (119 tracks). Local files cover **437 / 477 lesson placements**; the remaining **40** are the bot-gated YouTube videos.
- **Union across both files:** 279 unique direct audio files (116 overlap, 100 v4-only, 63 v5-only), 116 unique podcast episodes (55 overlap, 17 v4-only, 44 v5-only), 40 unique YouTube videos, and 13 SoundCloud playlists (119 tracks).
- **Subtle fix during download:** 5 Cyrillic-filename `.wav` URLs required RFC 3986 percent-encoding of the path component (`Борщ.wav`, `Верба.wav`, `Державний-прапор-України.wav`, `Хліб.wav`, `Незалежність.wav`); all 5 downloaded cleanly.

## Credits and licences as stated on sources

| Source | Speaker / credit | Licence note as stated on source | Handling |
| --- | --- | --- | --- |
| Ukrainian Lessons (direct files, ULP/FMU episodes, YouTube) | Anna Ohoiko / Ukrainian Lessons (audition podcast episodes for any named guest) | Page footer: `© Ukrainian Lessons 2016-2026`. [Terms and conditions](https://www.ukrainianlessons.com/terms-and-conditions/): all intellectual property rights remain with Anna Ogoiko / third parties; no Creative Commons licence stated; no right or licence transferred to reproduce or redistribute without permission. | Local reference store; keep visible credit beside any player. |
| Yabluko Elementary (13 SoundCloud playlists) | Mariana Burak / School of Ukrainian Language and Culture, UCU ([publisher page](https://studyukrainian.org.ua/books/yabluko-ukrainian-elementary/audio-elementary-level/)) | SoundCloud API metadata reports `license: all-rights-reserved` (uploader: `School of Ukrainian Language and Culture  UCU`). Publisher page returned HTTP 429 on GET during this run. | **Private audition copies only** (`audition_only: true` on all 119 manifest records) until UCU's answer on public use is recorded. |

## Failures and residuals

1. **Yabluko Elementary — 91 / 119 tracks failed (`HTTP Error 403: Forbidden`).** Playlist 1 (`introduction`, 24/24) and tracks 1–4 of `module 1` downloaded cleanly. Starting at `module 1` track 5 (`ukrainian-school-ucu/29-15-06`), SoundCloud returned `ERROR: [soundcloud] <slug>: Unable to download JSON metadata: HTTP Error 403: Forbidden (caused by <HTTPError 403: Forbidden>)` for individual tracks. Re-probing track 1 (`212196949`, which had just downloaded) also returned 403, confirming a host/API rate-limit or temporary block rather than a track-level restriction; the playlist API endpoint still returned metadata. Remaining estimated size: ~205 MiB. **Owner/next step:** Retry the 91 missing Yabluko tracks later with `yt-dlp --sleep-interval` (or from a non-throttled session) into the same `data/datasets/a1-media/yabluko/` tree and regenerate `manifest.json`.
2. **Anna Ohoiko YouTube videos — 0 / 40 downloaded (bot verification gate).** Two consecutive probes (`hvB3VpcR3ZE`, `t6QpqZRIJPY`) returned: `ERROR: [youtube] <id>: Sign in to confirm you’re not a bot. Use --cookies-from-browser or --cookies for the authentication.` Stopped probing after two consecutive hits to respect the anti-bot gate; the remaining 38 videos are recorded in `manifest.json` as `not_attempted_after_host_bot_gate`. **Owner/next step:** Operator/CTO decision on whether to supply authenticated download from a user browser or keep YouTube videos linked only via oEmbed/publisher pages.
3. **`.gitignore` entry (minor follow-up).** `data/datasets/a1-media/` is outside Git tracking and already covered by `data/datasets` in `scripts/config/backup-allowlist.json` (so `scripts/backup-data.sh` does not treat it as uncovered), but `data/datasets/a1-media/` is not yet listed in `.gitignore`. Not edited here because `.gitignore` is outside this task's owned paths.

## Yabluko Elementary playlists (all `audition_only: true`)

| Playlist | Lesson | Downloaded | Failed | Stored size | Stored duration | Embed / API URL |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Yabluko · introduction | L06 | 24/24 | 0 | 30.65 MiB | 26.6 min | `https://api.soundcloud.com/playlists/120121575` |
| Yabluko · module 1 | L07 | 4/13 | 9 | 10.98 MiB | 9.5 min | `https://api.soundcloud.com/playlists/120121897` |
| Yabluko · module 2 | L09 | 0/9 | 9 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120122139` |
| Yabluko · module 3 | L13 | 0/8 | 8 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120122346` |
| Yabluko · module 4 | L19 | 0/8 | 8 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120122563` |
| Yabluko · module 5 | L23 | 0/9 | 9 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120123108` |
| Yabluko · module 6 | L25 | 0/7 | 7 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120124166` |
| Yabluko · module 7 | L31 | 0/7 | 7 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120158607` |
| Yabluko · module 8 | L37 | 0/6 | 6 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120158752` |
| Yabluko · module 9 | L40 | 0/8 | 8 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120158936` |
| Yabluko · module 10 | L47 | 0/4 | 4 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120159337` |
| Yabluko · module 11 | L52 | 0/9 | 9 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120159676` |
| Yabluko · module 12 | L64 | 0/7 | 7 | 0.00 MiB | 0.0 min | `https://api.soundcloud.com/playlists/120159882` |

### Yabluko tracks (28 downloaded, 91 failed — all `audition_only: true`)

| Playlist | Track | Title | Status | Bytes | Duration (s) | SHA-256 (prefix) / Error |
| --- | --- | --- | --- | ---: | ---: | --- |
| introduction | 01 | Запис 1 | downloaded | 2,855,280 | 141.5 | `c0bcbeda0297` |
| introduction | 02 | Запис 2 Ок 23,06 | downloaded | 1,712,370 | 84.8 | `ac12d196c5e3` |
| introduction | 03 | Запис 3 | downloaded | 1,150,291 | 57.0 | `dff0c0d14d29` |
| introduction | 04 | Запис 4 | downloaded | 934,343 | 46.3 | `2a0a96a5542b` |
| introduction | 05 | Запис 5 Ок 15,06 | downloaded | 1,473,010 | 73.0 | `12c5ef497aa2` |
| introduction | 06 | Запис 6 | downloaded | 2,315,672 | 114.8 | `1d11fcf1ac99` |
| introduction | 07 | Запис 7 | downloaded | 3,433,268 | 170.2 | `1d9607a7bda1` |
| introduction | 08 | Запис 8 | downloaded | 374,606 | 18.5 | `4769435b38fb` |
| introduction | 09 | Запис 9 | downloaded | 927,785 | 45.9 | `87f4a78767e0` |
| introduction | 10 | Запис 10 Ок 23,06 | downloaded | 324,335 | 20.2 | `c83c0f0c7d97` |
| introduction | 11 | Запис 11 24,06 | downloaded | 860,336 | 42.6 | `273b63e37c94` |
| introduction | 12 | Запис 12 Ок 23,06 | downloaded | 618,642 | 30.6 | `08788c333507` |
| introduction | 13 | Запис 13 | downloaded | 952,610 | 47.2 | `b89ca9b5a2ee` |
| introduction | 14 | Запис 14 | downloaded | 1,072,068 | 53.1 | `a4df4107863b` |
| introduction | 15 | Запис 15 | downloaded | 568,523 | 28.1 | `948544fb667c` |
| introduction | 16 | Запис 16 | downloaded | 597,096 | 29.5 | `54071ed2c1ee` |
| introduction | 17 | Запис 17 | downloaded | 578,828 | 28.7 | `2760bfcf4797` |
| introduction | 18 | Запис 18 Ок 23,06 | downloaded | 1,252,870 | 62.1 | `11a728c39f18` |
| introduction | 19 | Запис 19 | downloaded | 1,443,501 | 71.5 | `b82806dc3fdf` |
| introduction | 20 | Запис 20 | downloaded | 705,756 | 34.9 | `26d75d2a0688` |
| introduction | 21 | Запис 21 | downloaded | 2,467,906 | 122.3 | `c1b17b59b77c` |
| introduction | 22 | Запис 22 | downloaded | 1,964,837 | 97.4 | `52da5df9e408` |
| introduction | 23 | Запис 23 | downloaded | 834,105 | 41.3 | `880283c01c8f` |
| introduction | 24 | Запис 24 | downloaded | 2,719,912 | 134.8 | `edba6273e9eb` |
| module 1 | 01 | Запис 25 Ок 23,06 | downloaded | 1,007,882 | 49.9 | `d747d647bcd8` |
| module 1 | 02 | Запис 26 | downloaded | 2,727,875 | 135.2 | `5ec511b7f063` |
| module 1 | 03 | Запис 27 Ок 23,06 | downloaded | 4,273,132 | 211.8 | `e5f7c1599f34` |
| module 1 | 04 | Запис 28 Ок 23,06 | downloaded | 3,504,945 | 173.7 | `ab625923da1d` |
| module 1 | 05 | Запис 29 Ок 15,06 | failed | — | 136.0 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 06 | Запис 30 Ок 23,06 | failed | — | 132.5 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 07 | Запис 31 | failed | — | 67.6 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 08 | Запис 32 Ок 23,06 | failed | — | 90.8 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 09 | Запис 33 | failed | — | 78.5 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 10 | Запис 34 Ок 15,06 (1) | failed | — | 85.1 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 11 | Запис 34 Ок 15,06 | failed | — | 85.1 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 12 | Запис 35 24,06 | failed | — | 39.1 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 1 | 13 | Запис 36 | failed | — | 39.5 | ERROR: [soundcloud] ukrainian-school-ucu/29-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 2 | 01 | Запис 37 | failed | — | 21.5 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 02 | Запис 39 | failed | — | 59.0 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 03 | Запис 40 | failed | — | 160.7 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 04 | Запис 41 | failed | — | 41.1 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 05 | Запис 42 | failed | — | 35.4 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 06 | Запис 43 Ок 23,06 | failed | — | 224.4 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 07 | Запис 44 Ок 23,06 | failed | — | 93.3 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 08 | Запис 45 Ок 23,06 | failed | — | 58.8 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 2 | 09 | Запис 46 | failed | — | 86.9 | ERROR: [soundcloud] ukrainian-school-ucu/37-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 01 | Запис 47 | failed | — | 115.7 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 02 | Запис 48 | failed | — | 46.0 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 03 | Запис 49 | failed | — | 25.7 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 04 | Запис 51 24,06 | failed | — | 206.0 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 05 | Запис 52 Ок 23,06 | failed | — | 66.6 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 06 | Запис 53 Ок 15,06 | failed | — | 59.9 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 07 | Запис 54 | failed | — | 46.9 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 3 | 08 | Запис 55 Ок | failed | — | 210.1 | ERROR: [soundcloud] ukrainian-school-ucu/47-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 01 | Запис 56 Ок | failed | — | 93.5 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 02 | Запис 57 | failed | — | 77.3 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 03 | Запис 58 | failed | — | 72.4 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 04 | Запис 59 Ок 23,06 | failed | — | 103.8 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 05 | Запис 59 24,06 | failed | — | 103.8 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 06 | Запис 60 | failed | — | 45.6 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 07 | Запис 61 Ок | failed | — | 50.6 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 4 | 08 | Запис 62 | failed | — | 161.9 | ERROR: [soundcloud] ukrainian-school-ucu/56-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 01 | Запис 63 Ок | failed | — | 50.9 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 02 | Запис 64 | failed | — | 132.4 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 03 | Запис 65 Ок | failed | — | 88.7 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 04 | Запис 66 Ок | failed | — | 89.9 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 05 | Запис 67 | failed | — | 84.1 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 06 | Запис 68 Ок 15,06 | failed | — | 240.9 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 07 | Запис 69 | failed | — | 41.9 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 08 | Запис 70 Ок | failed | — | 133.6 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 5 | 09 | Запис 71 Ок | failed | — | 224.3 | ERROR: [soundcloud] ukrainian-school-ucu/63-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 6 | 01 | Запис 72 Ок 15,06 | failed | — | 195.4 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 02 | Запис 73 Ок | failed | — | 121.5 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 03 | Запис 74 | failed | — | 54.5 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 04 | Запис 75 | failed | — | 266.1 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 05 | Запис 76 Ок | failed | — | 157.6 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 06 | Запис 77 | failed | — | 98.6 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 6 | 07 | Запис 78 | failed | — | 202.8 | ERROR: [soundcloud] ukrainian-school-ucu/72-15-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 7 | 01 | Запис 79 Ок | failed | — | 181.4 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 02 | Запис 80 | failed | — | 80.5 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 03 | Запис 81 | failed | — | 62.6 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 04 | Запис 82 | failed | — | 60.9 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 05 | Запис 83 Ок 15,06 | failed | — | 136.0 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 06 | Запис 84 24,06 | failed | — | 345.6 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 7 | 07 | Запис 85 Ок 15,06 | failed | — | 497.1 | ERROR: [soundcloud] ukrainian-school-ucu/79-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 01 | Запис 86 | failed | — | 32.4 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 02 | Запис 87 Ок 15,06 | failed | — | 109.2 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 03 | Запис 88 Ок 23,06 | failed | — | 213.9 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 04 | Запис 89 Ок 15,06 | failed | — | 50.6 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 05 | Запис 90 Ок 23,06 | failed | — | 76.8 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 8 | 06 | Запис 91 Ок 23,06 | failed | — | 110.1 | ERROR: [soundcloud] ukrainian-school-ucu/86-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 9 | 01 | Запис 92 Ок 23,06 | failed | — | 232.6 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 02 | Запис 93 Ок 15,06 | failed | — | 165.9 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 03 | Запис 94 Ок 23,06 | failed | — | 66.3 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 04 | Запис 95 Ок 15,06 | failed | — | 182.1 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 05 | Запис 96 Ок 23,06 | failed | — | 97.4 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 06 | Запис 97 | failed | — | 70.8 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 07 | Запис 98 Ок 15,06 | failed | — | 74.7 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 9 | 08 | Запис 99 - 1 Нова Нумерація | failed | — | 124.7 | ERROR: [soundcloud] ukrainian-school-ucu/92-23-06: Unable to download JSON metadata: HTTP Error 403: Forbidden |
| module 10 | 01 | Запис 99 Нова Нумерація | failed | — | 246.3 | ERROR: [soundcloud] ukrainian-school-ucu/99-2: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 10 | 02 | Запис 100 Нова Нумерація | failed | — | 72.3 | ERROR: [soundcloud] ukrainian-school-ucu/99-2: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 10 | 03 | Запис 101 Нова Нумерація | failed | — | 310.0 | ERROR: [soundcloud] ukrainian-school-ucu/99-2: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 10 | 04 | Запис 102 Нова Нумерація | failed | — | 129.9 | ERROR: [soundcloud] ukrainian-school-ucu/99-2: Unable to download JSON metadata: HTTP Error 403: Forbidden (ca |
| module 11 | 01 | Запис 103 Нова Нумерація | failed | — | 51.3 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 02 | Запис 104 Нова Нумерація | failed | — | 157.3 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 03 | Запис 105 Нова Нумерація | failed | — | 61.3 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 04 | Запис 106 Нова Нумерація | failed | — | 115.8 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 05 | Запис 107 Нова Нумерація | failed | — | 52.1 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 06 | Запис 108 Нова Нумерація | failed | — | 157.5 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 07 | Запис 109 Нова Нумерація | failed | — | 204.8 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 08 | Запис 110 Нова Нумерація | failed | — | 73.8 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 11 | 09 | Запис 111 Нова Нумерація | failed | — | 97.6 | ERROR: [soundcloud] ukrainian-school-ucu/103-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 01 | Запис 112 Нова Нумерація | failed | — | 282.2 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 02 | Запис 113 Нова Нумерація | failed | — | 131.7 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 03 | Запис 114 Нова Нумерація | failed | — | 98.7 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 04 | Запис 115 Нова Нумерація | failed | — | 77.0 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 05 | Запис 116 Нова Нумерація | failed | — | 39.8 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 06 | Запис 117 Нова Нумерація | failed | — | 181.1 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |
| module 12 | 07 | Запис 118 Нова Нумерація | failed | — | 37.4 | ERROR: [soundcloud] ukrainian-school-ucu/112-1: Unable to download JSON metadata: HTTP Error 403: Forbidden (c |

## Downloaded Anna Ohoiko podcast episodes (116 / 116)

| File | Source page | Bytes | Duration (s) | SHA-256 (prefix) | Lessons | v4 clips |
| --- | --- | ---: | ---: | --- | --- | --- |
| `episodes/ulp-001-5566339.mp3` | [page](https://www.ukrainianlessons.com/episode1/) | 12,446,429 | 1035.6 | `28608bcfcb9e` | L08 | — |
| `episodes/ulp-010-5566312.mp3` | [page](https://www.ukrainianlessons.com/episode10/) | 10,791,194 | 895.5 | `972a232744b4` | L12, L63 | 12-B4, 12-C |
| `episodes/ulp-107-5566021.mp3` | [page](https://www.ukrainianlessons.com/episode107/) | 18,098,836 | 1506.5 | `529f13c0a509` | L16, L20 | 16-E, 20-C |
| `episodes/ulp-109-5566015.mp3` | [page](https://www.ukrainianlessons.com/episode109/) | 19,215,964 | 1599.6 | `18f38a7a339d` | L28 | 28-B |
| `episodes/ulp-011-5566309.mp3` | [page](https://www.ukrainianlessons.com/episode11/) | 9,415,923 | 783.0 | `b0f9e1d74c8e` | L04, L09, L14, L15, L23, L33, L34, L36, L51, L53, L64 | 14-C3, 15-B, 15-w05 (+8 more) |
| `episodes/ulp-012-5566306.mp3` | [page](https://www.ukrainianlessons.com/episode12/) | 10,829,712 | 900.8 | `38e52f00c538` | L24 | — |
| `episodes/ulp-128-5565958.mp3` | [page](https://www.ukrainianlessons.com/episode128/) | 18,264,583 | 1520.4 | `743c7c1b3e65` | L34 | 34-F2 |
| `episodes/ulp-013-5566303.mp3` | [page](https://www.ukrainianlessons.com/episode13/) | 10,300,160 | 856.7 | `1eb25a169a5d` | L17, L24 | 17-E |
| `episodes/ulp-014-5566300.mp3` | [page](https://www.ukrainianlessons.com/episode14/) | 13,740,942 | 1143.4 | `74785e4e4e29` | L23, L30 | 23-B |
| `episodes/ulp-015-5566297.mp3` | [page](https://www.ukrainianlessons.com/episode15/) | 13,861,648 | 1153.4 | `c32d09d8d1ac` | L27, L44 | — |
| `episodes/ulp-159-5565838.mp3` | [page](https://www.ukrainianlessons.com/episode159/) | 18,363,641 | 1526.2 | `f8b3bc351129` | L18 | 18-H |
| `episodes/ulp-016-5566294.mp3` | [page](https://www.ukrainianlessons.com/episode16/) | 10,579,869 | 880.0 | `df1f8f6a40da` | L34, L54 | 34-A |
| `episodes/ulp-017-5566291.mp3` | [page](https://www.ukrainianlessons.com/episode17/) | 9,031,019 | 750.9 | `443014491642` | L37, L40, L43 | 40-B, 43-A |
| `episodes/ulp-018-5566288.mp3` | [page](https://www.ukrainianlessons.com/episode18/) | 9,928,467 | 825.7 | `2150cec5c93d` | L38, L42 | 42-A, 42-C1, 42-C2, 42-D |
| `episodes/ulp-019-5566285.mp3` | [page](https://www.ukrainianlessons.com/episode19/) | 9,663,298 | 803.6 | `eae1ac378996` | L16, L19 | 19-B1, 19-B2 |
| `episodes/ulp-002-5566336.mp3` | [page](https://www.ukrainianlessons.com/episode2/) | 10,743,214 | 893.6 | `7acb1e618be6` | L07, L15 | 15-D |
| `episodes/ulp-020-5566282.mp3` | [page](https://www.ukrainianlessons.com/episode20/) | 13,465,035 | 1120.4 | `fcc4d14ed7a3` | L17, L37, L45 | 17-C, 45-A |
| `episodes/ulp-021-5566279.mp3` | [page](https://www.ukrainianlessons.com/episode21/) | 12,817,050 | 1066.4 | `1b31101d8b01` | L10, L14, L63 | 10-B, 10-B2, 10-D1 (+7 more) |
| `episodes/ulp-022-5566276.mp3` | [page](https://www.ukrainianlessons.com/episode22/) | 11,739,063 | 976.6 | `55ebdcc71c6b` | L22, L24, L38, L41, L58 | 24-A, 38-D, 41-A |
| `episodes/ulp-024-5566270.mp3` | [page](https://www.ukrainianlessons.com/episode24/) | 14,043,051 | 1168.6 | `10057d00f36b` | L25 | 25-A |
| `episodes/ulp-025-5566267.mp3` | [page](https://www.ukrainianlessons.com/episode25/) | 11,079,607 | 921.6 | `94dfe2db33af` | L18 | 18-C, 18-D1, 18-D2 (+3 more) |
| `episodes/ulp-026-5566264.mp3` | [page](https://www.ukrainianlessons.com/episode26/) | 11,152,563 | 927.7 | `e79033583218` | L32, L42 | — |
| `episodes/ulp-027-5566261.mp3` | [page](https://www.ukrainianlessons.com/episode27/) | 10,192,732 | 847.7 | `c4fc6ab5f463` | L32, L33 | — |
| `episodes/ulp-028-5566258.mp3` | [page](https://www.ukrainianlessons.com/episode28/) | 11,009,891 | 915.8 | `952867dcddbc` | L56 | — |
| `episodes/ulp-003-5566333.mp3` | [page](https://www.ukrainianlessons.com/episode3/) | 9,811,877 | 816.0 | `0dd18673c3a2` | L07, L08, L09, L10, L11, L14, L61 | 9-A, 9-C1, 9-C2 (+10 more) |
| `episodes/ulp-030-5566252.mp3` | [page](https://www.ukrainianlessons.com/episode30/) | 13,587,324 | 1130.6 | `baa0c3cffbc0` | L41, L42 | — |
| `episodes/ulp-031-5566249.mp3` | [page](https://www.ukrainianlessons.com/episode31/) | 10,835,232 | 901.3 | `9d3a4ff63ce3` | L18, L21 | 18-B |
| `episodes/ulp-032-5566246.mp3` | [page](https://www.ukrainianlessons.com/episode32/) | 11,515,828 | 958.0 | `48e9a3e78178` | L13, L18, L45 | 13-D, 13-D2, 18-A1, 18-A2 |
| `episodes/ulp-033-5566243.mp3` | [page](https://www.ukrainianlessons.com/episode33/) | 12,060,113 | 1003.3 | `38df98a7ce68` | L43 | — |
| `episodes/ulp-034-5566240.mp3` | [page](https://www.ukrainianlessons.com/episode34/) | 14,224,863 | 1183.7 | `64b9ad3bacfd` | L26, L57 | 26-A, 26-B |
| `episodes/ulp-035-5566237.mp3` | [page](https://www.ukrainianlessons.com/episode35/) | 11,287,767 | 939.0 | `646b3bd76ae8` | L17, L18, L19, L25, L28, L32, L45 | 17-D, 18-I, 19-G (+6 more) |
| `episodes/ulp-036-5566234.mp3` | [page](https://www.ukrainianlessons.com/episode36/) | 12,529,998 | 1042.5 | `e22cbcbd9576` | L15 | 15-A |
| `episodes/ulp-037-5566231.mp3` | [page](https://www.ukrainianlessons.com/episode37/) | 12,688,859 | 1055.7 | `0f9ce7d8dc7f` | L10, L11, L13, L14, L28, L57, L63 | 10-w07, 11-w13, 14-A1 (+6 more) |
| `episodes/ulp-038-5566228.mp3` | [page](https://www.ukrainianlessons.com/episode38/) | 13,437,741 | 1118.1 | `4085ffe3b2a4` | L07, L08, L14, L15, L17, L25, L30, L34 | 14-B1, 14-B2, 14-B3 (+4 more) |
| `episodes/ulp-004-5566330.mp3` | [page](https://www.ukrainianlessons.com/episode4/) | 12,819,208 | 1066.6 | `518b84921ad5` | L08, L09, L13, L14, L38, L44, L61 | 9-B, 9-B2, 9-E1 (+6 more) |
| `episodes/ulp-041-5566219.mp3` | [page](https://www.ukrainianlessons.com/episode41/) | 17,274,902 | 1437.9 | `5fbad9016138` | L33, L64 | — |
| `episodes/ulp-042-5566216.mp3` | [page](https://www.ukrainianlessons.com/episode42/) | 14,430,613 | 1200.9 | `57b719db6be6` | L11, L15, L19, L20, L21, L31, L44 | 11-w12, 15-w03, 15-w04 (+17 more) |
| `episodes/ulp-043-5566213.mp3` | [page](https://www.ukrainianlessons.com/episode43/) | 17,037,702 | 1418.1 | `e842735b13e0` | L20, L21, L40 | 21-D, 40-D |
| `episodes/ulp-044-5566210.mp3` | [page](https://www.ukrainianlessons.com/episode44/) | 14,860,840 | 1236.7 | `35040fa237cb` | L34, L55 | 34-F1 |
| `episodes/ulp-045-5566207.mp3` | [page](https://www.ukrainianlessons.com/episode45/) | 16,144,537 | 1343.7 | `ced8a95fb17d` | L18, L21, L22, L39 | 18-G, 21-E1, 21-E2 (+2 more) |
| `episodes/ulp-046-5566204.mp3` | [page](https://www.ukrainianlessons.com/episode46/) | 17,212,911 | 1432.7 | `addda7ffa504` | L48 | — |
| `episodes/ulp-048-5566198.mp3` | [page](https://www.ukrainianlessons.com/episode48/) | 16,511,706 | 1374.3 | `37d276440850` | L27 | 27-A |
| `episodes/ulp-005-5566327.mp3` | [page](https://www.ukrainianlessons.com/episode5/) | 13,574,278 | 1129.5 | `7a210ca8d65f` | L14, L16, L17, L19 | 14-E1, 14-E2, 14-E3 (+8 more) |
| `episodes/ulp-050-5566192.mp3` | [page](https://www.ukrainianlessons.com/episode50/) | 18,717,035 | 1558.1 | `4d968dc55a19` | L29, L30 | 30-A |
| `episodes/ulp-052-5566186.mp3` | [page](https://www.ukrainianlessons.com/episode52/) | 14,308,262 | 1190.7 | `79602ee7fe26` | L19 | 19-H |
| `episodes/ulp-054-5566180.mp3` | [page](https://www.ukrainianlessons.com/episode54/) | 12,545,969 | 1043.8 | `a7e0904e8f9e` | L15, L16 | 16-G |
| `episodes/ulp-055-5566177.mp3` | [page](https://www.ukrainianlessons.com/episode55/) | 19,779,544 | 1646.6 | `dc8caa8e353a` | L29, L41 | 29-B, 41-D |
| `episodes/ulp-057-5566171.mp3` | [page](https://www.ukrainianlessons.com/episode57/) | 18,885,270 | 1572.1 | `64504f7e7539` | L27 | — |
| `episodes/ulp-058-5566168.mp3` | [page](https://www.ukrainianlessons.com/episode58/) | 13,758,534 | 1144.9 | `3aec42ae588f` | L53 | — |
| `episodes/ulp-059-5566165.mp3` | [page](https://www.ukrainianlessons.com/episode59/) | 15,840,075 | 1318.3 | `d637ab7667d3` | L39 | — |
| `episodes/ulp-006-5566324.mp3` | [page](https://www.ukrainianlessons.com/episode6/) | 9,329,759 | 775.8 | `bec9378963f2` | L11, L12, L13 | 12-w03, 12-w04, 12-w12 (+9 more) |
| `episodes/ulp-060-5566162.mp3` | [page](https://www.ukrainianlessons.com/episode60/) | 16,663,737 | 1387.0 | `7f950ffdf351` | L64 | — |
| `episodes/ulp-062-5566156.mp3` | [page](https://www.ukrainianlessons.com/episode62/) | 15,221,682 | 1266.8 | `c7a911a65bbc` | L44 | 44-D |
| `episodes/ulp-063-5566153.mp3` | [page](https://www.ukrainianlessons.com/episode63/) | 13,832,479 | 1151.0 | `56766f118e26` | L61 | — |
| `episodes/ulp-066-5566144.mp3` | [page](https://www.ukrainianlessons.com/episode66/) | 16,818,018 | 1399.8 | `95fcbbd01519` | L34, L46, L54 | 34-C |
| `episodes/ulp-067-5566141.mp3` | [page](https://www.ukrainianlessons.com/episode67/) | 16,369,119 | 1362.4 | `ef93e996010e` | L26, L31, L37 | 31-A, 31-C, 37-B |
| `episodes/ulp-068-5566138.mp3` | [page](https://www.ukrainianlessons.com/episode68/) | 16,972,584 | 1412.7 | `9a032a026c46` | L32, L33, L38, L60 | 32-A, 33-A, 38-F |
| `episodes/ulp-069-5566135.mp3` | [page](https://www.ukrainianlessons.com/episode69/) | 16,490,696 | 1372.5 | `b17a90eb22ce` | L62 | — |
| `episodes/ulp-007-5566321.mp3` | [page](https://www.ukrainianlessons.com/episode7/) | 9,961,617 | 828.5 | `8761f101240c` | L11, L12, L15 | 11-C, 12-A, 12-B1 (+10 more) |
| `episodes/ulp-070-5566132.mp3` | [page](https://www.ukrainianlessons.com/episode70/) | 17,368,382 | 1445.7 | `739528d05be6` | L63 | — |
| `episodes/ulp-008-5566318.mp3` | [page](https://www.ukrainianlessons.com/episode8/) | 11,368,224 | 945.7 | `f315f1bb0b78` | L15, L16 | 16-B |
| `episodes/ulp-082-5566096.mp3` | [page](https://www.ukrainianlessons.com/episode82/) | 15,235,311 | 1267.9 | `462f042ad606` | L44 | 44-G |
| `episodes/ulp-083-5566093.mp3` | [page](https://www.ukrainianlessons.com/episode83/) | 15,885,135 | 1322.1 | `8ccfc95263c4` | L16 | 16-F |
| `episodes/ulp-009-5566315.mp3` | [page](https://www.ukrainianlessons.com/episode9/) | 9,813,987 | 816.2 | `7a597724ce86` | L19, L47, L49 | 19-A, 19-D1, 19-D2, 19-D3 |
| `episodes/ulp-092-5566066.mp3` | [page](https://www.ukrainianlessons.com/episode92/) | 15,860,966 | 1320.1 | `cd80a5d78ddf` | L20 | 20-A |
| `episodes/ulp-099-5566045.mp3` | [page](https://www.ukrainianlessons.com/episode99/) | 20,057,702 | 1669.8 | `2efd27f5fa0d` | L44 | 44-F |
| `episodes/fmu-001-5565304.mp3` | [page](https://www.ukrainianlessons.com/fmu1/) | 5,457,855 | 452.8 | `e10f6714267f` | L09, L13 | 9-F |
| `episodes/fmu-010-5923354.mp3` | [page](https://www.ukrainianlessons.com/fmu10/) | 4,131,432 | 342.1 | `2e186530eb6b` | L58, L59 | — |
| `episodes/fmu-011-6025927.mp3` | [page](https://www.ukrainianlessons.com/fmu11/) | 4,298,999 | 355.6 | `b831a51afbd2` | L23 | — |
| `episodes/fmu-012-6026002.mp3` | [page](https://www.ukrainianlessons.com/fmu12/) | 5,940,966 | 492.2 | `b35d6a0df077` | L23 | — |
| `episodes/fmu-013-6026050.mp3` | [page](https://www.ukrainianlessons.com/fmu13/) | 4,849,833 | 401.4 | `8cee2c29d786` | L24 | — |
| `episodes/fmu-014-6206632.mp3` | [page](https://www.ukrainianlessons.com/fmu14/) | 5,038,002 | 418.0 | `af95a9b8b37f` | L09, L14, L16, L36 | 14-C1, 14-C2, 14-C4 |
| `episodes/fmu-015-6206890.mp3` | [page](https://www.ukrainianlessons.com/fmu15/) | 3,802,771 | 314.8 | `c298c8bdddbc` | L44 | — |
| `episodes/fmu-016-6206731.mp3` | [page](https://www.ukrainianlessons.com/fmu16/) | 4,483,379 | 371.5 | `1f4bf9bd642d` | L24 | — |
| `episodes/fmu-017-6206746.mp3` | [page](https://www.ukrainianlessons.com/fmu17/) | 4,122,344 | 341.6 | `b3adae05f376` | L49 | — |
| `episodes/fmu-018-6459307.mp3` | [page](https://www.ukrainianlessons.com/fmu18/) | 4,879,428 | 404.1 | `6cd5129d08f4` | L50 | — |
| `episodes/fmu-019-6508993.mp3` | [page](https://www.ukrainianlessons.com/fmu19/) | 4,652,409 | 385.0 | `e0dd3c9cc5d0` | L12, L13, L17, L49 | 13-B, 13-B slow, 13-C1 (+2 more) |
| `episodes/fmu-002-5584993.mp3` | [page](https://www.ukrainianlessons.com/fmu2/) | 4,892,536 | 405.6 | `2729e818dc6d` | L09, L26, L31, L34 | 26-C |
| `episodes/fmu-020-6508990.mp3` | [page](https://www.ukrainianlessons.com/fmu20/) | 4,360,944 | 360.9 | `1945b43e5766` | L10, L11 | 11-A, 11-A slow, 11-B |
| `episodes/fmu-021-6610096.mp3` | [page](https://www.ukrainianlessons.com/fmu21/) | 4,904,861 | 406.0 | `bb406df29726` | L07, L09, L36 | 9-G1, 9-G2, 9-G3 (+2 more) |
| `episodes/fmu-022-6610093.mp3` | [page](https://www.ukrainianlessons.com/fmu22/) | 6,007,912 | 497.4 | `0302b6628266` | L62 | — |
| `episodes/fmu-023-6728743.mp3` | [page](https://www.ukrainianlessons.com/fmu23/) | 7,031,559 | 583.5 | `4d6395b0dc43` | L30 | — |
| `episodes/fmu-024-6770026.mp3` | [page](https://www.ukrainianlessons.com/fmu24/) | 4,826,653 | 399.6 | `eb147b52f59a` | L23, L36 | 23-A, 36-A |
| `episodes/fmu-025-6770029.mp3` | [page](https://www.ukrainianlessons.com/fmu25/) | 6,163,937 | 511.1 | `e1c6ed784080` | L30 | — |
| `episodes/fmu-027-6770035.mp3` | [page](https://www.ukrainianlessons.com/fmu27/) | 4,270,947 | 352.7 | `78e7123ec657` | L61 | — |
| `episodes/fmu-028-6770038.mp3` | [page](https://www.ukrainianlessons.com/fmu28/) | 5,341,431 | 442.4 | `a42a73851e2d` | L54 | — |
| `episodes/fmu-029-6770041.mp3` | [page](https://www.ukrainianlessons.com/fmu29/) | 5,776,369 | 478.6 | `f9231405b482` | L28, L33 | 33-C |
| `episodes/fmu-003-5611792.mp3` | [page](https://www.ukrainianlessons.com/fmu3/) | 4,085,646 | 338.3 | `33c8eda6d6bf` | L39 | — |
| `episodes/fmu-030-6770203.mp3` | [page](https://www.ukrainianlessons.com/fmu30/) | 5,912,416 | 489.9 | `0ea7eff7bc88` | L41 | — |
| `episodes/fmu-033-7427968.mp3` | [page](https://www.ukrainianlessons.com/fmu33/) | 5,076,583 | 420.9 | `5884a57b47e9` | L11, L12 | 12-w02 |
| `episodes/fmu-034-7427515.mp3` | [page](https://www.ukrainianlessons.com/fmu34/) | 4,574,594 | 379.0 | `14a896bf1df4` | L15, L16 | 16-A, 16-A slow, 16-C (+5 more) |
| `episodes/fmu-035-7427965.mp3` | [page](https://www.ukrainianlessons.com/fmu35/) | 3,633,192 | 300.1 | `50beedfd0780` | L15, L16 | 16-D1, 16-D2, 16-D3 (+3 more) |
| `episodes/fmu-036-7671634.mp3` | [page](https://www.ukrainianlessons.com/fmu36/) | 4,890,984 | 404.8 | `f5b762405a51` | L36 | 36-C |
| `episodes/fmu-039-7671652.mp3` | [page](https://www.ukrainianlessons.com/fmu39/) | 4,178,673 | 345.3 | `3ff1d65dc10e` | L17, L18 | 17-B |
| `episodes/fmu-004-5691448.mp3` | [page](https://www.ukrainianlessons.com/fmu4/) | 4,904,392 | 406.2 | `7851bbdb7b01` | L39 | — |
| `episodes/fmu-040-7671655.mp3` | [page](https://www.ukrainianlessons.com/fmu40/) | 5,696,155 | 472.6 | `02c8df46b518` | L34 | — |
| `episodes/fmu-041-8033534.mp3` | [page](https://www.ukrainianlessons.com/fmu41/) | 5,280,272 | 437.2 | `892fcbb1bb7c` | L17, L19, L36 | 17-w11, 17-w12 |
| `episodes/fmu-042-8050283.mp3` | [page](https://www.ukrainianlessons.com/fmu42/) | 3,597,152 | 297.6 | `9c70349d1487` | L19 | — |
| `episodes/fmu-043-8050345.mp3` | [page](https://www.ukrainianlessons.com/fmu43/) | 4,843,947 | 401.4 | `a9c2f5f3a9fa` | L17, L39 | 17-A, 17-A slow, 39-C |
| `episodes/fmu-044-8050286.mp3` | [page](https://www.ukrainianlessons.com/fmu44/) | 3,490,571 | 288.5 | `3501c5ae6d5c` | L19 | — |
| `episodes/fmu-046-8050348.mp3` | [page](https://www.ukrainianlessons.com/fmu46/) | 5,750,280 | 477.0 | `2a924da05688` | L20, L21, L47, L55 | 21-C1, 21-C2, 21-C3 (+2 more) |
| `episodes/fmu-047-8172960.mp3` | [page](https://www.ukrainianlessons.com/fmu47/) | 6,129,872 | 508.5 | `b860df2338dc` | L55 | — |
| `episodes/fmu-048-8181936.mp3` | [page](https://www.ukrainianlessons.com/fmu48/) | 4,026,809 | 332.8 | `6cb581775e79` | L48 | — |
| `episodes/fmu-049-8172962.mp3` | [page](https://www.ukrainianlessons.com/fmu49/) | 4,981,478 | 413.0 | `be9e5d5266e9` | L19, L37, L47, L48, L49 | 19-F, 37-C1, 37-C2 |
| `episodes/fmu-005-5691451.mp3` | [page](https://www.ukrainianlessons.com/fmu5/) | 4,526,133 | 374.4 | `c4d08ade6363` | L40, L43 | 43-B |
| `episodes/fmu-050-8230921.mp3` | [page](https://www.ukrainianlessons.com/fmu50/) | 5,069,146 | 420.5 | `a18c6d86d232` | L08 | — |
| `episodes/fmu-052-8230924.mp3` | [page](https://www.ukrainianlessons.com/fmu52/) | 4,020,975 | 332.5 | `43a6f1ed9999` | L18, L52 | 18-F1, 18-F2 |
| `episodes/fmu-053-8230925.mp3` | [page](https://www.ukrainianlessons.com/fmu53/) | 5,197,694 | 431.0 | `efe7063c8cfc` | L52 | — |
| `episodes/fmu-054-8360916.mp3` | [page](https://www.ukrainianlessons.com/fmu54/) | 6,307,365 | 523.3 | `66a91cfde5b3` | L37, L51, L53 | 37-A |
| `episodes/fmu-057-8360921.mp3` | [page](https://www.ukrainianlessons.com/fmu57/) | 7,952,296 | 660.5 | `52620a0eb21f` | L22, L24, L31, L33, L46 | 24-B |
| `episodes/fmu-058-8360922.mp3` | [page](https://www.ukrainianlessons.com/fmu58/) | 5,396,948 | 447.1 | `db24a373519e` | L25, L29, L35 | 29-A, 29-C, 35-A |
| `episodes/fmu-059-8360923.mp3` | [page](https://www.ukrainianlessons.com/fmu59/) | 4,624,220 | 383.0 | `38f774f58f92` | L56 | — |
| `episodes/fmu-060-8360924.mp3` | [page](https://www.ukrainianlessons.com/fmu60/) | 5,873,235 | 487.5 | `e9cfc582a833` | L08 | — |
| `episodes/fmu-007-5767741.mp3` | [page](https://www.ukrainianlessons.com/fmu7/) | 4,498,474 | 372.7 | `72f090ca4037` | L17, L19, L47, L49 | 19-E1, 19-E2, 19-E3 |
| `episodes/fmu-008-5767720.mp3` | [page](https://www.ukrainianlessons.com/fmu8/) | 4,680,692 | 388.0 | `c2e68b7dfa18` | L37 | — |
| `episodes/fmu-009-5923279.mp3` | [page](https://www.ukrainianlessons.com/fmu9/) | 5,400,838 | 448.0 | `70c8f5525eaf` | L35 | — |

## Downloaded Anna Ohoiko direct audio files (279 / 279)

Full SHA-256 hashes, exact download URLs, and clip intervals are in `data/datasets/a1-media/manifest.json`.

| File | Source page | Bytes | Duration (s) | SHA-256 (prefix) | Lessons | v4 clips |
| --- | --- | ---: | ---: | --- | --- | --- |
| `direct/2019/10/4.-oho.mp3` | [page](https://www.ukrainianlessons.com/exclamations/) | 22,131 | 1.62 | `12d6dfed85d5` | L13 | 13-w06 |
| `direct/2021/11/Prohramist.mp3` | [page](https://www.ukrainianlessons.com/business-ukrainian/) | 16,516 | 1.13 | `13f5b3d6dc96` | L16 | 16-w04 |
| `direct/2021/12/Prynter.mp3` | [page](https://www.ukrainianlessons.com/business-ukrainian/) | 11,846 | 0.84 | `6dcfb2055fef` | L22 | 22-w01 |
| `direct/2021/12/Vidpustka.mp3` | [page](https://www.ukrainianlessons.com/business-ukrainian/) | 27,524 | 1.53 | `9419276b7cc4` | L58 | — |
| `direct/2022/02/Shchastia.mp3` | [page](https://www.ukrainianlessons.com/emotions-in-ukrainian/) | 16,985 | 1.09 | `99c5b8471697` | L60 | — |
| `direct/2022/04/104_pershyi.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,987 | 0.82 | `57c19d437f08` | L26, L51 | — |
| `direct/2022/04/105_ponedilok.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,441 | 1.19 | `f113bc1f16ca` | L27, L32 | 32-w01 |
| `direct/2022/04/106_vivtorok.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,380 | 1.19 | `80bab08ff011` | L27, L32 | 32-w02 |
| `direct/2022/04/107_sereda.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,581 | 1.02 | `47a17047a116` | L27, L32 | 32-w03 |
| `direct/2022/04/108_chetver.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,582 | 0.99 | `e76d20676b42` | L32 | 32-w04 |
| `direct/2022/04/109_piatnytsia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,662 | 1.28 | `1b6c2bfc9420` | L27, L32 | 32-w05 |
| `direct/2022/04/110_subota.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,825 | 1.22 | `6e8f26fa85af` | L27, L32 | 32-w06 |
| `direct/2022/04/111_nedilia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,370 | 1.16 | `f5249f7ef8c5` | L27, L32, L56 | 32-w07 |
| `direct/2022/04/112_misiatsi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,041 | 1.10 | `1801b645c844` | L33 | 33-w02 |
| `direct/2022/04/113_sichen.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,371 | 1.19 | `71f066e63175` | L33 | 33-w03 |
| `direct/2022/04/114_liutyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,712 | 1.13 | `0d7888e17c32` | L33 | 33-w04 |
| `direct/2022/04/115_berezen.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,465 | 1.25 | `eeb8a19ed481` | L33 | 33-w05 |
| `direct/2022/04/116_kviten.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,976 | 1.07 | `29dce5a695ed` | L33 | 33-w06 |
| `direct/2022/04/117_traven.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,559 | 1.05 | `c60bd6db89a6` | L28, L33 | 33-w07 |
| `direct/2022/04/118_cherven.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,590 | 1.28 | `9398720380f2` | L33 | 33-w08 |
| `direct/2022/04/119_lypen.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,217 | 1.05 | `c28ebae47a93` | L33 | 33-w09 |
| `direct/2022/04/120_serpen.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,383 | 1.13 | `3baeac47d19e` | L33 | 33-w10 |
| `direct/2022/04/121_veresen.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,822 | 1.25 | `58f54ff5207b` | L28, L33 | 33-w11 |
| `direct/2022/04/122_zhovten.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,250 | 1.22 | `b48370de3a2f` | L33 | 33-w12 |
| `direct/2022/04/123_lystopad.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,657 | 1.28 | `d2e5e9382a2c` | L28, L33 | 33-w13 |
| `direct/2022/04/124_hruden.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,293 | 1.07 | `8000033af731` | L28, L33 | 33-w14 |
| `direct/2022/04/126_chornyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,052 | 1.10 | `ab2534edbc87` | L18, L55 | 18-w02 |
| `direct/2022/04/127_synii.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,123 | 1.02 | `650408a8923b` | L18 | 18-w10 |
| `direct/2022/04/128_blakytnyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,066 | 1.25 | `01e5fafcf24e` | L18 | 18-w06 |
| `direct/2022/04/129_korychnevyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,536 | 1.19 | `b9fc2cdedd3a` | L18, L21 | 18-w09 |
| `direct/2022/04/12_mene_zvaty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,655 | 1.34 | `9fbb378ddaa3` | L07, L09 | 9-w03 |
| `direct/2022/04/12_odynadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,274 | 1.03 | `c054ae8545d0` | L19 | 19-w01 |
| `direct/2022/04/130_zelenyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,641 | 1.28 | `8d299735e63c` | L18 | 18-w04 |
| `direct/2022/04/131_pershoho.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,672 | 0.85 | `250b77dfa0e3` | L33, L60 | 33-w15 |
| `direct/2022/04/131_siryi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,069 | 1.10 | `c4fe20406d52` | L18, L21 | 18-w08 |
| `direct/2022/04/132_druhoho.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,661 | 0.99 | `592e5712e9b8` | L33, L60 | 33-w16 |
| `direct/2022/04/132_pomaranchevyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,234 | 1.36 | `861bb2e5a869` | L18 | 18-w12 |
| `direct/2022/04/133_rozhevyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,694 | 1.25 | `6d64a3417739` | L18 | 18-w11 |
| `direct/2022/04/133_tretoho.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,462 | 0.84 | `beb4e26db754` | L33, L60 | 33-w17 |
| `direct/2022/04/134_fioletovyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,079 | 1.36 | `347c92137453` | L18 | 18-w13 |
| `direct/2022/04/135_chervonyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,851 | 1.28 | `b162664f2545` | L18, L21 | 18-w03 |
| `direct/2022/04/135_piatoho.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 10,892 | 0.99 | `377ef9d1a60a` | L33 | 33-w18 |
| `direct/2022/04/136_bilyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,955 | 1.07 | `c388093e0555` | L18 | 18-w01 |
| `direct/2022/04/137_zhovtyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,381 | 1.19 | `8d344221815e` | L18, L21 | 18-w05 |
| `direct/2022/04/138_velykyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,539 | 1.22 | `66275b6bda65` | L17, L45 | 17-w02 |
| `direct/2022/04/13_dvanadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,350 | 1.11 | `a869c3b98ccb` | L19 | 19-w02 |
| `direct/2022/04/13_vam_ne_holodno.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 21,126 | 1.91 | `dbdb7e0ef2c4` | L34, L52 | 34-w01 |
| `direct/2022/04/13_yak_vas_zvaty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 16,138 | 1.44 | `430ef142be97` | L09 | 9-w04 |
| `direct/2022/04/140_deshevyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,043 | 1.16 | `5bd00a620a84` | L17, L45 | 17-w08 |
| `direct/2022/04/141_dorohyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,391 | 1.19 | `a03e344fc7a9` | L17, L45 | 17-w07 |
| `direct/2022/04/144_staryi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,697 | 1.05 | `68ff449b2eed` | L17 | 17-w05 |
| `direct/2022/04/146_novyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,713 | 1.10 | `f755e97fe2b1` | L17 | 17-w04 |
| `direct/2022/04/147_chystyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,277 | 1.13 | `f52640c19753` | L17 | 17-w09 |
| `direct/2022/04/14_anhiiskoiu.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 12,932 | 1.06 | `751b21f871ea` | L10 | 10-w03 |
| `direct/2022/04/14_duzhe_pryiemno.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,181 | 1.26 | `8f427aa1e1a7` | L09 | 9-w05 |
| `direct/2022/04/14_trynadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,404 | 1.07 | `53fe6ada000e` | L19 | 19-w03 |
| `direct/2022/04/152_harnyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,068 | 1.25 | `3644eae44978` | L17 | 17-w06 |
| `direct/2022/04/155_shvydkyi.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,215 | 1.31 | `cca2ce5ae053` | L51 | — |
| `direct/2022/04/159_zavzhdy.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,110 | 1.25 | `731acf47d6f1` | L29 | — |
| `direct/2022/04/15_chotyrnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,594 | 1.20 | `8887a9ed446b` | L19 | 19-w04 |
| `direct/2022/04/15_polskoiu.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 13,449 | 1.15 | `47f339006fb0` | L10 | 10-w05 |
| `direct/2022/04/15_vzaiemno.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,001 | 0.99 | `329514178adc` | L09 | 9-w06 |
| `direct/2022/04/166_blyzko.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,827 | 1.25 | `3edc52ef26e7` | L37 | — |
| `direct/2022/04/167_daleko.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,056 | 1.10 | `1886b51974ce` | L37 | — |
| `direct/2022/04/16_piatnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,560 | 1.15 | `ef5b5905b509` | L19 | 19-w05 |
| `direct/2022/04/16_yisty.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 14,553 | 1.19 | `fd57f6e106c1` | L05, L24, L27 | 27-w01 |
| `direct/2022/04/171_bereznia.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 10,190 | 0.97 | `cc6b1a38c67f` | L33, L60 | 33-w19 |
| `direct/2022/04/173_travnia.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,594 | 0.84 | `69ee77e1c543` | L33, L60 | 33-w20 |
| `direct/2022/04/176_serpnia.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,090 | 1.05 | `0e077a180fca` | L33 | 33-w21 |
| `direct/2022/04/177_veresnia.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 11,290 | 1.02 | `8f173cff4ff5` | L33 | 33-w22 |
| `direct/2022/04/17_pyty.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 13,717 | 1.18 | `6e071921be5a` | L23, L27 | 27-w02 |
| `direct/2022/04/17_shistnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,699 | 1.14 | `6b7e8ab660dc` | L19 | 19-w06 |
| `direct/2022/04/181_kotra_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 12,799 | 1.18 | `d0a4427697fe` | L26, L31, L62, L64 | 31-w01 |
| `direct/2022/04/182_druha_hodyna_sorok_piat_khvylyn.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 30,687 | 2.76 | `3542ac30c3d3` | L31 | 31-E |
| `direct/2022/04/183_o_kotrii_hodyni.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,176 | 1.35 | `e7502e3d37b4` | L26, L31, L53 | 31-w02 |
| `direct/2022/04/186_persha_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,983 | 1.44 | `73b8de66c92d` | L26, L31 | 31-w03 |
| `direct/2022/04/187_druha_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 14,651 | 1.45 | `cb5689703a01` | L26, L31, L40 | 31-w04 |
| `direct/2022/04/188_tretia_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 14,778 | 1.39 | `fc9fe3b77131` | L26, L31, L53, L64 | 31-w05 |
| `direct/2022/04/189_chetverta_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 18,880 | 1.62 | `4c7ebd92a80d` | L26, L31 | 31-w06 |
| `direct/2022/04/18_simnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 16,117 | 1.15 | `69fba305d3dd` | L19 | 19-w07 |
| `direct/2022/04/190_piata_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,511 | 1.48 | `4f4a53cb418d` | L31 | 31-w07 |
| `direct/2022/04/191_shosta_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 19,031 | 1.71 | `eff6bf8de616` | L31 | 31-w08 |
| `direct/2022/04/192_soma_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 18,271 | 1.75 | `c49e8462a3c7` | L31 | 31-w09 |
| `direct/2022/04/193_vosma_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 18,170 | 1.78 | `c5ace7d3a912` | L31 | 31-w10 |
| `direct/2022/04/194_deviata_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 19,059 | 1.78 | `26392f466833` | L31 | 31-w11 |
| `direct/2022/04/195_desiata_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 19,839 | 1.79 | `a90e4b219552` | L31 | 31-w12 |
| `direct/2022/04/196_odynadtsiata_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 20,517 | 1.92 | `3704ac70a3f8` | L31 | 31-w13 |
| `direct/2022/04/197_dvanadtsiata_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 21,328 | 1.95 | `619bfd328c32` | L31 | 31-w14 |
| `direct/2022/04/19_ukrainskoiu.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 15,276 | 1.40 | `6f7e1e63d388` | L10, L14 | 10-w04 |
| `direct/2022/04/19_visimnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,539 | 1.20 | `001f84837455` | L19 | 19-w08 |
| `direct/2022/04/1_dobryi_den.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,692 | 1.28 | `7648d1def9d8` | L07, L09 | 9-w02 |
| `direct/2022/04/1_nul.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 7,480 | 0.72 | `ddbf00711540` | L16 | — |
| `direct/2022/04/20_deviatnadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 14,786 | 1.24 | `96c33bcd84bd` | L19 | 19-w09 |
| `direct/2022/04/20_spaty.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 16,637 | 1.37 | `8f83ef3123a2` | L27, L29 | 27-w03 |
| `direct/2022/04/21_dvadtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 11,422 | 0.90 | `bc18e540515b` | L19 | 19-w10 |
| `direct/2022/04/21_tut.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 11,685 | 0.94 | `cce9598adaeb` | L01, L20 | 20-w01 |
| `direct/2022/04/22_tam.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 11,421 | 1.00 | `030e90513f06` | L01, L15, L32 | 15-w23 |
| `direct/2022/04/22_trydtsiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 10,534 | 0.85 | `f8e2cef49f91` | L19 | 19-w11 |
| `direct/2022/04/23_do_pobachennia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,932 | 1.19 | `6b27008a94b0` | L14 | 14-w02 |
| `direct/2022/04/23_sorok.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 11,081 | 0.86 | `71ac2cb33122` | L19 | 19-w12 |
| `direct/2022/04/24_khto.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 7,716 | 0.68 | `cc04770a167c` | L10, L11, L28 | 11-w01, 28-w01 |
| `direct/2022/04/24_piatdesiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 12,333 | 0.94 | `8e50a7b0b4fb` | L19, L49 | 19-w13 |
| `direct/2022/04/25_shistdesiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 14,498 | 1.03 | `f442924ce13e` | L19, L49 | 19-w14 |
| `direct/2022/04/25_vanna.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 13,561 | 1.18 | `592f6082f3fc` | L19, L39 | 39-w01 |
| `direct/2022/04/26_kukhnia.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 13,351 | 1.17 | `b90eaa8de46a` | L17, L19, L39 | 17-w10, 39-w02 |
| `direct/2022/04/26_shcho.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,539 | 0.81 | `6c60b729d05f` | L06, L10, L11, L28 | 11-w02, 28-w02 |
| `direct/2022/04/26_simdesiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 15,307 | 1.13 | `a7221e1f8417` | L19 | 19-w15 |
| `direct/2022/04/27_shcho_vy_robyte.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 16,531 | 1.45 | `ee85b1bd28d6` | L24, L29 | 24-w01 |
| `direct/2022/04/27_vashe_lizhko.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 23,081 | 1.95 | `52779267e6c3` | L20 | 20-w15 |
| `direct/2022/04/27_visimdesiat.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 14,784 | 1.19 | `c6c2f2916d35` | L19 | 19-w16 |
| `direct/2022/04/28_devianosto.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 13,296 | 1.15 | `b071353de385` | L19 | 19-w17 |
| `direct/2022/04/28_vasha_kimnata.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 22,432 | 1.91 | `390573d071ad` | L20 | 20-w14 |
| `direct/2022/04/28_yakyi_yaka_yake_yaki.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 37,329 | 3.72 | `2cf8845a6312` | L14, L17, L46 | 17-w01 |
| `direct/2022/04/29_sto.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 9,439 | 0.68 | `9d85b19a8b18` | L19, L48 | 19-w18 |
| `direct/2022/04/29_yaka_vasha_adresa.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 20,961 | 1.98 | `32e9e51a5857` | L35, L36, L39, L62 | 39-w08 |
| `direct/2022/04/2_pryvit.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,604 | 0.71 | `9ad59ddaab7e` | L08, L09, L61 | 9-w01 |
| `direct/2022/04/30_yak_pyshetsia_vashe_imia.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 23,884 | 2.10 | `2862ec2fa637` | L09, L14 | 14-w04 |
| `direct/2022/04/31_chyi_tse_dity.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 18,691 | 1.74 | `b4f193464b27` | L21 | 21-w06 |
| `direct/2022/04/32_de.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,391 | 0.87 | `8e2e67834542` | L15, L28 | 15-w22, 28-w03 |
| `direct/2022/04/36_zvidky.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,989 | 1.16 | `5a3721a0c250` | L09, L13, L41, L42, L44 | 9-w07, 44-w01 |
| `direct/2022/04/37_zvidky_vy_pryikhaly.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 21,328 | 2.03 | `0f8653e869b5` | L44 | 44-w02 |
| `direct/2022/04/39_os.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 14,603 | 1.08 | `7195241032ae` | L20 | 20-w02 |
| `direct/2022/04/39_tse.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 10,743 | 0.79 | `2c17d51bc8be` | L11 | 11-w03 |
| `direct/2022/04/40_mii_nomer_telefonu.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 20,757 | 1.80 | `41542eb2b26e` | L14 | 14-w03 |
| `direct/2022/04/42_chomu.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,824 | 1.02 | `be2500abab38` | L59 | — |
| `direct/2022/04/42_mylo.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 11,735 | 1.08 | `f0a0fd886d9f` | L50 | — |
| `direct/2022/04/43_skilky_vam_rokiv.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 19,609 | 1.58 | `69b567fdf56c` | L17, L19 | 19-w19 |
| `direct/2022/04/44_skilky.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,580 | 1.25 | `f9b5e00734c6` | L17 | — |
| `direct/2022/04/45_odyn_rik.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 11,473 | 0.93 | `c1d4f58417a3` | L17, L19 | 19-w22 |
| `direct/2022/04/46_dva_try_chotyry_roky.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 26,538 | 2.45 | `00ed46a280c8` | L17, L19 | 19-w23 |
| `direct/2022/04/47_piat_shist_rokiv.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 24,405 | 2.16 | `12c5bd8771c6` | L19 | 19-w24 |
| `direct/2022/04/48_ya.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,248 | 0.96 | `baf69847523c` | L07 | — |
| `direct/2022/04/49_ty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 7,944 | 0.93 | `596b568115f6` | L08, L09 | 9-w08 |
| `direct/2022/04/4_dobryi_vechir.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,551 | 1.02 | `75d84c9c4c5b` | L14 | 14-w01 |
| `direct/2022/04/4_try.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 6,752 | 0.56 | `5d009c0d04db` | L16 | — |
| `direct/2022/04/50_telefon.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 14,869 | 1.27 | `b27a59d9b0ae` | L13, L44 | 13-w08 |
| `direct/2022/04/50_vin.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,641 | 0.99 | `eefb22a8e1f5` | L09 | 9-w10 |
| `direct/2022/04/51_vona.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,848 | 1.10 | `78556a232a94` | L09 | 9-w11 |
| `direct/2022/04/52_vono.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,534 | 1.07 | `9c420c97a008` | L09 | 9-w12 |
| `direct/2022/04/53_my.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 7,892 | 0.93 | `2f38427d747e` | L09, L12 | 9-w13 |
| `direct/2022/04/54_vy.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,077 | 0.90 | `08c631543bf3` | L09 | 9-w09 |
| `direct/2022/04/55_hroshi.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 15,542 | 1.30 | `0e1145174993` | L49 | — |
| `direct/2022/04/55_vony.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,485 | 1.02 | `87bd82636f30` | L09, L22 | 9-w14 |
| `direct/2022/04/56_mii.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 7,894 | 0.87 | `3347c3d1b810` | L12 | 12-w16 |
| `direct/2022/04/56_skilky_tse_koshtuie.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 20,469 | 1.58 | `c29bbfa295f1` | L19, L47 | 19-w20 |
| `direct/2022/04/58_tvii.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,353 | 1.02 | `4304bb11cece` | L12 | 12-w18 |
| `direct/2022/04/59_yoho.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,206 | 0.90 | `c87c85ec8847` | L12 | 12-w20 |
| `direct/2022/04/5_chotyry.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 10,220 | 0.84 | `b6cf4ac2bfd8` | L16 | — |
| `direct/2022/04/5_tak.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 6,359 | 0.59 | `678184dce114` | L01, L11 | 11-w04 |
| `direct/2022/04/60_yii.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,488 | 1.05 | `bfed2f9ad37e` | L12 | 12-w21 |
| `direct/2022/04/62_dvi_try_chotyry_hryvni.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 25,890 | 2.43 | `f97850f2e699` | L19 | 19-w25 |
| `direct/2022/04/62_nash.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,933 | 1.19 | `44196d12223d` | L15 | 15-w17 |
| `direct/2022/04/63_piat_shist_hryven.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 23,908 | 2.19 | `01df916c64b8` | L19 | 19-w26 |
| `direct/2022/04/63_vash.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,935 | 1.13 | `e057c385f148` | L09 | 9-w16 |
| `direct/2022/04/64_yikhnii.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,546 | 1.22 | `5c057ab19d58` | L15 | 15-w20 |
| `direct/2022/04/65_simia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,171 | 1.16 | `711f43ad7a0b` | L11, L12 | 12-w01 |
| `direct/2022/04/66_druzhyna.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,056 | 1.28 | `748b5bf5c050` | L12 | 12-w14 |
| `direct/2022/04/67_cholovik.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,106 | 1.07 | `04bd093e501b` | L12 | 12-w13 |
| `direct/2022/04/69_dity.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,873 | 1.10 | `23ac96d38584` | L12 | 12-w15 |
| `direct/2022/04/6_ni.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 5,498 | 0.52 | `6294a41a98ff` | L11 | 11-w05 |
| `direct/2022/04/70_dochka.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,698 | 1.16 | `2a8e6b3e5a2f` | L12 | 12-w11 |
| `direct/2022/04/71_syn.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,644 | 0.84 | `06eebe8432c5` | L02, L11, L12, L43 | 12-w10 |
| `direct/2022/04/74_babusia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,250 | 1.25 | `d76a012777c5` | L11, L12, L43 | 12-w07 |
| `direct/2022/04/75_didus.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,701 | 1.10 | `2d884c4509b3` | L12 | 12-w08 |
| `direct/2022/04/76_sestra.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,066 | 1.02 | `a9b894076528` | L11, L12 | 12-w06 |
| `direct/2022/04/77_brat.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,164 | 0.90 | `30c3a6c1944e` | L12 | 12-w05 |
| `direct/2022/04/83_sohodni.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,560 | 1.22 | `084819adb458` | L25 | — |
| `direct/2022/04/84_zavtra.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,624 | 1.10 | `dc6b3a3f52f0` | L25, L26, L53, L54, L56, L57, L59, L64 | 26-w02 |
| `direct/2022/04/86_vchora.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,571 | 1.02 | `8c9b7a1014d0` | L32 | — |
| `direct/2022/04/88_den.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,155 | 0.90 | `4405d24d183f` | L04 | — |
| `direct/2022/04/8_povtoryty.mp3` | [page](https://www.ukrainianlessons.com/ph-language/) | 12,774 | 1.13 | `7095f10c13a2` | L09 | — |
| `direct/2022/04/90_yak_davno_vy_v_berlini.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 23,083 | 2.02 | `6a3a248286ac` | L38 | 38-S1 |
| `direct/2022/04/91_vechir.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,113 | 0.99 | `ca817047a11d` | L08 | — |
| `direct/2022/04/92_hodyna.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 11,129 | 1.13 | `6ee7469372d6` | L26 | — |
| `direct/2022/04/96_misiats.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,616 | 1.13 | `b2c628f47f10` | L28, L33 | 33-w01 |
| `direct/2022/04/97_rik.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,783 | 0.87 | `4756b5201993` | L17, L19 | 19-w21 |
| `direct/2022/04/9_diakuiu.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,863 | 0.81 | `dea92971a89b` | L08 | — |
| `direct/2022/04/extra_101_vy_hovoryte.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 19,041 | 1.50 | `671e05434242` | L10 | 10-w02 |
| `direct/2022/04/extra_103_dumaty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,277 | 0.76 | `4edc3d4a5b0c` | L58 | — |
| `direct/2022/04/extra_117_khotity.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,173 | 0.68 | `817ed844332b` | L23, L26, L58, L59 | 26-w01 |
| `direct/2022/04/extra_128_yizha.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 8,891 | 0.67 | `192373683b1f` | L05 | — |
| `direct/2022/04/extra_129_voda.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 7,483 | 0.59 | `daeaeb2fa7bc` | L03, L15, L23 | 15-w10 |
| `direct/2022/04/extra_132_hotuvaty.mp3` | [page](https://www.ukrainianlessons.com/ph-needs/) | 11,684 | 0.98 | `fffdf424bfba` | L23, L29 | 23-w02 |
| `direct/2022/04/extra_133_chyslo.mp3` | [page](https://www.ukrainianlessons.com/ph-numbers/) | 10,035 | 0.79 | `fa25cd663d3d` | L60 | — |
| `direct/2022/04/extra_14_robyty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 9,467 | 0.67 | `3ced9f582f7b` | L25, L29 | 25-w02 |
| `direct/2022/04/extra_35_ity.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,138 | 0.58 | `0f97fbd4ee74` | L38, L41 | 41-w05 |
| `direct/2022/04/extra_42_yikhaty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,329 | 0.79 | `5594826516b6` | L39, L41 | 41-w12 |
| `direct/2022/04/extra_43_ya_yidu.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,137 | 1.10 | `17605e04dc33` | L39, L41 | 41-w13 |
| `direct/2022/04/extra_46_my_yidemo.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,633 | 1.14 | `08c4d51bea95` | L39, L41 | 41-w16 |
| `direct/2022/04/extra_47_vy_yidete.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,892 | 1.14 | `ae5ca9ae4dc5` | L39, L41 | 41-w17 |
| `direct/2022/04/extra_63_meni_podobaietsia.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 20,448 | 1.61 | `d804b496c167` | L23, L30 | 23-w03 |
| `direct/2022/04/extra_69_dyvytys.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 12,101 | 0.89 | `72996cb3d584` | L29 | 29-w01 |
| `direct/2022/04/extra_7_buty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 8,529 | 0.64 | `060b081b0e76` | L32 | — |
| `direct/2022/04/extra_82_bachyty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 10,929 | 0.77 | `25f57b885da2` | L25, L43 | 25-w03 |
| `direct/2022/04/extra_96_hovoryty.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 13,512 | 0.98 | `4f070f711a21` | L14, L25, L59 | 25-w01 |
| `direct/2022/04/extra_97_ya_hovoriu.mp3` | [page](https://www.ukrainianlessons.com/ph-essential/) | 14,738 | 1.11 | `129cdac7e266` | L10 | 10-w01 |
| `direct/2022/05/10_batko.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 8,861 | 0.85 | `2893f56f207f` | L15 | 15-w01 |
| `direct/2022/05/10_vchytel_vchytelka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 20,931 | 1.96 | `f5903cb59e5c` | L16 | 16-w01 |
| `direct/2022/05/11_vykladach_vykladachka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 27,193 | 2.52 | `2a04e91210b9` | L16 | 16-w03 |
| `direct/2022/05/14_klas.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 9,387 | 0.67 | `18048d0dd7a6` | L22 | — |
| `direct/2022/05/16_odiah.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 8,449 | 0.75 | `aa3906806c99` | L21 | — |
| `direct/2022/05/17_palto.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 8,759 | 0.74 | `7e1b2190fb88` | L43 | — |
| `direct/2022/05/1_de.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 5,554 | 0.44 | `9350e426f169` | L38 | 38-w01 |
| `direct/2022/05/1_shkola.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 9,490 | 0.81 | `205b79740124` | L05, L22, L38 | 38-w09 |
| `direct/2022/05/20_dzhynsy.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 10,558 | 0.90 | `f970da1e75e8` | L18, L20 | 18-w14 |
| `direct/2022/05/21_misto.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,058 | 0.65 | `c04dc5a56fcd` | L09, L13 | 9-w15 |
| `direct/2022/05/22_pyty.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 7,326 | 0.61 | `5dea78e63327` | L23 | — |
| `direct/2022/05/22_u_misti.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 9,256 | 0.75 | `7be314ff61e8` | L13, L38, L63 | 38-w04 |
| `direct/2022/05/23_selo.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,160 | 0.60 | `c9903d0edf79` | L13, L15 | 15-w02 |
| `direct/2022/05/24_u_seli.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,770 | 0.60 | `89e4fc8cb54e` | L38 | 38-S2 |
| `direct/2022/05/25_sorochka.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 12,281 | 0.91 | `729817837fb8` | L21 | — |
| `direct/2022/05/25_vulytsia.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,631 | 0.73 | `e9fb9bf3d3e1` | L18, L35 | 18-w15 |
| `direct/2022/05/26_na_vulytsi.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,299 | 0.84 | `9d96c2179704` | L35, L38 | 38-w08 |
| `direct/2022/05/27_idit.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,920 | 0.70 | `1a7e9e7835d2` | L38, L42 | 42-w01 |
| `direct/2022/05/27_spaty.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 10,691 | 0.86 | `b04efbd5e561` | L29 | — |
| `direct/2022/05/28_priamo.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 6,648 | 0.55 | `691bee309c4c` | L38, L42 | 42-w02 |
| `direct/2022/05/29_kostium.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 9,409 | 0.82 | `2e79b14f37be` | L45 | — |
| `direct/2022/05/29_povernit.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,589 | 0.86 | `e94a54d1433f` | L38, L42 | 42-w03 |
| `direct/2022/05/2_kudy.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,352 | 0.58 | `b51948c0fc1c` | L39, L41, L42 | 41-w01 |
| `direct/2022/05/30_anhliiska.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 12,019 | 0.97 | `77942db0588b` | L10 | 10-w08 |
| `direct/2022/05/30_livoruch.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,251 | 0.84 | `9812928b71cf` | L38, L42 | 42-w04 |
| `direct/2022/05/30_svetr.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 10,196 | 0.71 | `3a57dec67522` | L13, L21 | 13-w09 |
| `direct/2022/05/31_pravoruch.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,328 | 0.81 | `64d30dba0afa` | L38, L42 | 42-w05 |
| `direct/2022/05/32_bud_laska.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 12,697 | 1.13 | `4c2274e92890` | L13, L24, L34, L51, L62 | 13-w07 |
| `direct/2022/05/32_istoriia.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 10,454 | 0.87 | `30f77c20e95d` | L33 | — |
| `direct/2022/05/36_muzyka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 9,515 | 0.86 | `a52d7600514a` | L30 | — |
| `direct/2022/05/36_on_tam.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,549 | 0.72 | `1f65fa871d5b` | L20, L21 | 20-w03 |
| `direct/2022/05/40_riukzak.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 11,183 | 0.91 | `e5aee0b32a61` | L11 | 11-w11 |
| `direct/2022/05/40_yisty.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 10,375 | 0.88 | `3fbcd353a1ae` | L05, L24 | — |
| `direct/2022/05/41_huliaty.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 9,934 | 0.92 | `eb411cf8dea8` | L23, L30, L56, L58, L64 | 23-w01 |
| `direct/2022/05/41_knyha.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 8,059 | 0.70 | `f44378861c80` | L10, L11 | 11-w09 |
| `direct/2022/05/44_aeroport.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,901 | 0.89 | `458c37e2346a` | L41 | — |
| `direct/2022/05/45_kompiuter.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 9,909 | 0.81 | `2ca7bb539c6d` | L20, L44 | 20-w13 |
| `direct/2022/05/45_u_vas_ye.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 12,566 | 1.16 | `187c9fd1216a` | L13, L50 | 13-w03 |
| `direct/2022/05/47_avtovokzal.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 12,099 | 0.99 | `3d43b7a876e2` | L41 | — |
| `direct/2022/05/48_avtobusna_zupynka.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 19,795 | 1.60 | `e0c4b643dad6` | L43 | 43-w03 |
| `direct/2022/05/49_tserkva.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,736 | 0.70 | `cbc6ad15da7c` | L37 | — |
| `direct/2022/05/4_kudy_vy_ydete.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 12,936 | 1.08 | `bcf55ea88005` | L41 | 41-w02 |
| `direct/2022/05/50_sumochka.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 13,221 | 1.00 | `923deda7c789` | L11, L20 | 11-w10 |
| `direct/2022/05/50_tsentr_mista.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 13,821 | 1.10 | `4391bc6b9aa3` | L37, L40 | 40-w01 |
| `direct/2022/05/52_zoshyt.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 10,091 | 0.75 | `51952774444e` | L10, L11, L50 | 11-w06 |
| `direct/2022/05/54_papir.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 7,537 | 0.61 | `bf8552cf4900` | L50 | — |
| `direct/2022/05/55_ruchka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 9,177 | 0.77 | `0b2d20e8ff38` | L10, L11, L34, L50 | 11-w07 |
| `direct/2022/05/56_hodynnyk.mp3` | [page](https://www.ukrainianlessons.com/ph-clothing/) | 11,787 | 0.99 | `b28d49b79175` | L43 | — |
| `direct/2022/05/56_olivets.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 11,212 | 0.91 | `bada55ce8214` | L10, L11, L50 | 11-w08 |
| `direct/2022/05/57_likarnia.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 9,414 | 0.80 | `ca09e3d26746` | L51 | — |
| `direct/2022/05/58_hotel.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,981 | 0.67 | `3619fddc4083` | L36 | — |
| `direct/2022/05/60_rushnyk.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 9,595 | 0.79 | `f88992570940` | L50 | — |
| `direct/2022/05/61_biblioteka.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 12,203 | 1.05 | `29d2bacb276f` | L32, L37, L40 | 40-w02 |
| `direct/2022/05/62_mechet.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 9,598 | 0.76 | `964a428bf575` | L37 | — |
| `direct/2022/05/63_kinoteatr.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 11,760 | 0.95 | `4252f68b0ee1` | L37 | — |
| `direct/2022/05/64_muzei.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,563 | 0.61 | `553a5680add9` | L20, L21, L37, L42 | 21-w04 |
| `direct/2022/05/64_pererva.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 8,576 | 0.80 | `bf43c53a0056` | L25 | — |
| `direct/2022/05/65_apteka.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 9,674 | 0.74 | `7b62dff9565d` | L38, L51 | 38-w13 |
| `direct/2022/05/65_yidalna.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 10,608 | 1.03 | `cc176b2d357b` | L23 | — |
| `direct/2022/05/66_politsiia.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,944 | 0.72 | `d58ed8bcd72a` | L51 | — |
| `direct/2022/05/67_kurs.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 8,708 | 0.66 | `53f1dfc6cff4` | L22 | — |
| `direct/2022/05/67_poshta.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,743 | 0.60 | `712aafe8b0d1` | L35 | — |
| `direct/2022/05/6_khodimo.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 7,561 | 0.63 | `abe24135f411` | L36 | 36-w01 |
| `direct/2022/05/70_druh_podruha_druzi.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 27,565 | 3.26 | `c6cf9c62faa4` | L21 | 21-w05 |
| `direct/2022/05/73_biblioteka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 13,792 | 1.21 | `2b14d29b8c40` | L32 | — |
| `direct/2022/05/74_obid.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 7,428 | 0.62 | `0cc3f9b31752` | L25 | — |
| `direct/2022/05/74_stantsiia_metro.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 17,136 | 1.33 | `d399ef532a32` | L39, L40, L43 | 43-w06 |
| `direct/2022/05/7_universytet.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 14,005 | 1.12 | `fa72478bc91c` | L22 | — |
| `direct/2022/05/83_avtobus.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 10,900 | 0.81 | `09838ec196da` | L39, L43 | 43-w02 |
| `direct/2022/05/83_sport.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 11,239 | 0.89 | `2be7217c7675` | L30 | — |
| `direct/2022/05/86_zariadka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 10,325 | 0.83 | `c35455093777` | L44 | — |
| `direct/2022/05/87_futbol.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 8,811 | 0.76 | `ea31a8f37531` | L30 | — |
| `direct/2022/05/87_litak.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,500 | 0.65 | `5e80b217c942` | L41 | — |
| `direct/2022/05/89_taksi.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 8,816 | 0.61 | `b99239967fa2` | L02 | — |
| `direct/2022/05/8_batky.mp3` | [page](https://www.ukrainianlessons.com/ph-children/) | 9,568 | 0.82 | `fa181b30740d` | L11, L12 | 12-w09 |
| `direct/2022/05/90_poizd.mp3` | [page](https://www.ukrainianlessons.com/ph-places/) | 9,127 | 0.67 | `b070c63d7af0` | L40, L43 | 43-w07 |
| `direct/2022/05/92_miach.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 8,658 | 0.75 | `03545cb7263d` | L06 | — |
| `direct/2022/05/9_student_studentka.mp3` | [page](https://www.ukrainianlessons.com/ph-education/) | 24,431 | 2.13 | `8dd98ffcfa55` | L15, L16, L22, L63 | 16-w02 |
| `direct/2024/08/Борщ.wav` | [page](https://www.ukrainianlessons.com/ukrainian-national-symbols/) | 255,920 | 2.90 | `7c519f41bf74` | L24 | — |
| `direct/2024/08/Верба.wav` | [page](https://www.ukrainianlessons.com/ukrainian-national-symbols/) | 118,844 | 1.35 | `bed7330bec73` | L55 | — |
| `direct/2024/08/Державний-прапор-України.wav` | [page](https://www.ukrainianlessons.com/ukrainian-national-symbols/) | 554,442 | 6.29 | `dac193076889` | L18 | 18-w16 |
| `direct/2024/08/Хліб.wav` | [page](https://www.ukrainianlessons.com/ukrainian-national-symbols/) | 106,658 | 1.21 | `69e5e59f23a0` | L05, L15, L48 | 15-w15 |
| `direct/2025/08/Незалежність.wav` | [page](https://www.ukrainianlessons.com/powerful-ukrainian-words/) | 255,402 | 2.90 | `9dc5e772b2fb` | L61 | — |

## Failed YouTube videos (0 / 40)

| Video ID | Source page | Lesson | Error |
| --- | --- | --- | --- |
| [`1D-6MIw3OXY`](https://www.youtube.com/watch?v=1D-6MIw3OXY) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L05 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`7UsFBgSL91E`](https://www.youtube.com/watch?v=7UsFBgSL91E) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`8fKF7rEk2fo`](https://www.youtube.com/watch?v=8fKF7rEk2fo) | [page](https://www.ukrainianlessons.com/video-clothes/) | L21 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`9JdIBYCTWGw`](https://www.youtube.com/watch?v=9JdIBYCTWGw) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L06 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`BhASNxitC1A`](https://www.youtube.com/watch?v=BhASNxitC1A) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L04 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`Ez95H4ibuJo`](https://www.youtube.com/watch?v=Ez95H4ibuJo) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`GxHkwA7HllM`](https://www.youtube.com/watch?v=GxHkwA7HllM) | [page](https://www.ukrainianlessons.com/video-noun-gender/) | L19 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`HvplCKoBh_g`](https://www.youtube.com/watch?v=HvplCKoBh_g) | [page](https://www.ukrainianlessons.com/video-in-the-house/) | L19 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`J7sGEI4-xJo`](https://www.youtube.com/watch?v=J7sGEI4-xJo) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`JksSjjxyW5Y`](https://www.youtube.com/watch?v=JksSjjxyW5Y) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`KFlsroBW0dk`](https://www.youtube.com/watch?v=KFlsroBW0dk) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`O0bwRyyBQSc`](https://www.youtube.com/watch?v=O0bwRyyBQSc) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L05 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`QmBLieIuf6Q`](https://www.youtube.com/watch?v=QmBLieIuf6Q) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L06 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`UcjdjQXhAY8`](https://www.youtube.com/watch?v=UcjdjQXhAY8) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L05 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`UsJkbdsY2RA`](https://www.youtube.com/watch?v=UsJkbdsY2RA) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L04 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`V1hxBE_JbGg`](https://www.youtube.com/watch?v=V1hxBE_JbGg) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`VB1O6PmtYRU`](https://www.youtube.com/watch?v=VB1O6PmtYRU) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`W-1rCu0indE`](https://www.youtube.com/watch?v=W-1rCu0indE) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`WosCyeUONtQ`](https://www.youtube.com/watch?v=WosCyeUONtQ) | [page](https://www.ukrainianlessons.com/video-colors/) | L18 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`Z9TH0H4ShGo`](https://www.youtube.com/watch?v=Z9TH0H4ShGo) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`aFcvYfvQ2X4`](https://www.youtube.com/watch?v=aFcvYfvQ2X4) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`aq0cjB90s3w`](https://www.youtube.com/watch?v=aq0cjB90s3w) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L04 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`cJlal8XKBxo`](https://www.youtube.com/watch?v=cJlal8XKBxo) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L04 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`dIrGVcqPwqM`](https://www.youtube.com/watch?v=dIrGVcqPwqM) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L05 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`dVFJdVNwnpM`](https://www.youtube.com/watch?v=dVFJdVNwnpM) | [page](https://www.ukrainianlessons.com/video-fruits-vegetables/) | L47 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`fMGsQ5KPQgg`](https://www.youtube.com/watch?v=fMGsQ5KPQgg) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`g4Bh-lqzd48`](https://www.youtube.com/watch?v=g4Bh-lqzd48) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`gJFxRIPRZbI`](https://www.youtube.com/watch?v=gJFxRIPRZbI) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`gNjHqjTW9WQ`](https://www.youtube.com/watch?v=gNjHqjTW9WQ) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L06 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`gVnclpSI0DU`](https://www.youtube.com/watch?v=gVnclpSI0DU) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L04 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`haHRsFFZRQI`](https://www.youtube.com/watch?v=haHRsFFZRQI) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L06 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`hvB3VpcR3ZE`](https://www.youtube.com/watch?v=hvB3VpcR3ZE) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | yt-dlp: Sign in to confirm you’re not a bot |
| [`jHSx4gog_x0`](https://www.youtube.com/watch?v=jHSx4gog_x0) | [page](https://www.ukrainianlessons.com/video-100words/) | L64 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`m-jcLR_gK0k`](https://www.youtube.com/watch?v=m-jcLR_gK0k) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L01 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`t6QpqZRIJPY`](https://www.youtube.com/watch?v=t6QpqZRIJPY) | [page](https://www.ukrainianlessons.com/video-adjectives/) | L18 | yt-dlp: Sign in to confirm you’re not a bot |
| [`u44eCjR2Oz8`](https://www.youtube.com/watch?v=u44eCjR2Oz8) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L06 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`v6-3Xg52Buk`](https://www.youtube.com/watch?v=v6-3Xg52Buk) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`vNUfiKHPYaU`](https://www.youtube.com/watch?v=vNUfiKHPYaU) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L02 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`vpr58zJSJKc`](https://www.youtube.com/watch?v=vpr58zJSJKc) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L05 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |
| [`yhSAf41LX8I`](https://www.youtube.com/watch?v=yhSAf41LX8I) | [page](https://www.ukrainianlessons.com/ukrainian-alphabet/) | L03 | not_attempted_after_host_bot_gate (see hvB3VpcR3ZE, t6QpqZRIJPY) |

## Verification commands run

- Pre-download size probe across 279 direct files, 116 resolved Buzzsprout episode pages, and 13 SoundCloud playlists: `1.329 GB` estimated (excl. YouTube).
- Post-download SHA-256 and byte re-check across all 423 stored files: `423 files verified, 0 missing, 0 mismatch`, `orphans: 0`, `Yabluko audition_only check: 119/119 True`.
- `ffprobe` container/duration verification on every stored file: `0` warnings, `0` missing durations.
- Coverage reconciliation: `477/477` clips in `plans/a1-plan-v4-clips.json`; `437/477` lesson placements in `plans/a1-plan-v5/media-map.md` (40 failed are YouTube videos).
