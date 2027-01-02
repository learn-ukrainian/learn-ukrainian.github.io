"""Public page editions. Keep the index outside the sources read by the teacher."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Literal

from scripts.review import teacher_read as teacher
from scripts.review.teacher_read import A1_LESSONS_DIR_REL, ROOT, public_pages, story_source_path

INDEX = Path("site/page-versions")
# Steps whose proof is a file here. Readings, verdicts, approvals and sound runs need the publisher.
SITE_PROOFS = frozenset({"file", "json_field", "a1_receipt", "language_check"})
PAGE = re.compile(r"(?:(?:bio|hist)/[a-z0-9]+(?:-[a-z0-9]+)*|a1/lesson-[0-9]{2,})")


def pages(root: Path) -> list[str]:
    return [p for p in public_pages(root) if p != "a1/index"]


def directories(root: Path, page: str) -> list[Path]:
    """The page's own files, including both picture sizes and the actual recordings."""
    if not PAGE.fullmatch(page):
        raise ValueError(f"invalid page name {page!r}")
    if page.startswith("a1/"):
        slug = page.split("/")[1]
        directories = [root / A1_LESSONS_DIR_REL / slug, root / "site/public/audio" / page]
    else:
        directories = [story_source_path(page, root).parent]
    return [p.relative_to(root) for p in directories]


def inputs(root: Path, page: str) -> list[Path]:
    files = []
    for rel in directories(root, page):
        directory = root / rel
        if directory.is_symlink() or not directory.resolve().is_relative_to(root.resolve()):
            raise ValueError("linked page directory")
        for path in directory.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"linked page input {path.name}")
            if path.is_file():
                files.append(path.relative_to(root))
    if files and (root / ".git").exists():
        ignored = subprocess.run(
            ["git", "check-ignore", "-z", "--stdin"],
            check=False,
            cwd=root,
            input=b"".join(bytes(path) + b"\0" for path in files),
            capture_output=True,
            timeout=30,
        )
        if ignored.returncode not in (0, 1):
            raise ValueError("cannot determine ignored inputs")
        excluded = set(ignored.stdout.split(b"\0"))
        files = [path for path in files if bytes(path) not in excluded]
    return sorted(files)


def fingerprint(root: Path, page: str) -> str:
    """Bind the page key and sorted file names to the SHA-256 of each file."""
    hashes = {}
    for path in inputs(root, page):
        with (root / path).open("rb") as stream:
            hashes[path.as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    if not hashes:
        raise ValueError("no page inputs")
    if teacher.BAD_RECORDING_HASHES.keys() & set(hashes.values()):
        raise ValueError("withdrawn recording")
    return hashlib.sha256(json.dumps([page, hashes], separators=(",", ":")).encode()).hexdigest()


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def read_index(raw: bytes, page: str) -> dict[str, Any]:
    text = raw.decode("utf-8")
    # TruffleHog can mistake the change sentence beside a page fingerprint for a Phrase access token.
    if page.startswith("a1/") and re.search(r"phrase.{0,40}[0-9a-f]{64}", text, re.IGNORECASE | re.DOTALL):
        raise ValueError("reword the change sentence to avoid ‘phrase’ near the checksum, for example use ‘examples’")
    record = json.loads(text, object_pairs_hook=unique_fields)
    if not isinstance(record, dict) or set(record) != {"schema", "page", "selected", "kept"}:
        raise ValueError("invalid version record fields")
    if record["schema"] != "page-versions.v1" or record["page"] != page:
        raise ValueError("wrong schema or page")
    if not isinstance(record["kept"], list):
        raise ValueError("invalid kept editions")
    seen = set()
    for i, row in enumerate([record["selected"], *record["kept"]]):
        _edition(row, kept=bool(i))
        if row["sha256"] in seen:
            raise ValueError("duplicate or still waiting edition")
        seen.add(row["sha256"])
    return record


def _edition(row: dict[str, Any], *, kept: bool) -> None:
    fields = {"version", "date", "change", "sha256"}
    if kept and isinstance(row, dict) and row.get("state") == "former" and "bundle_sha256" in row:
        if not isinstance(row["bundle_sha256"], str) or not re.fullmatch("[a-f0-9]{64}", row["bundle_sha256"]):
            raise ValueError("invalid archived bundle")
        fields.add("bundle_sha256")
    if isinstance(row, dict) and "proof" in row:
        proof = row["proof"]
        if (
            str(row.get("version")).startswith(("0.9", "draft of "))
            or not isinstance(proof, dict)
            or set(proof) != {"head", "sha256", "inputs_sha256"}
            or any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-f0-9]{40}" if name == "head" else r"[a-f0-9]{64}", value)
                for name, value in proof.items()
            )
        ):
            raise ValueError("invalid publication proof")
        row = {k: v for k, v in row.items() if k != "proof"}
    if (
        not isinstance(row, dict)
        or set(row) != (fields | {"state"} if kept else fields)
        or not all(isinstance(value, str) for value in row.values())
        or (kept and row["state"] not in ("waiting", "former"))
    ):
        raise ValueError("invalid edition fields or state")
    if not re.fullmatch(r"0\.9|(?:draft of )?[1-9][0-9]*\.(?:0|[1-9][0-9]*)", row["version"]) or (
        row["version"].startswith("draft of ") and kept
    ):
        raise ValueError("invalid version")
    date = dt.date.fromisoformat(row["date"])
    if date.isoformat() != row["date"] or date > dt.datetime.now(dt.UTC).date():
        raise ValueError("expected an ISO date no later than today")
    note = row["change"].replace("\u00a0", " ").replace("\u202f", " ")
    if (
        not note.isprintable()
        or not re.fullmatch(r"[^!?<>]{1,199}[.!?]", note)
        or note != note.strip()
        or not any(c.isalnum() for c in note)
        or re.search(r"(?<!\b[A-Z])(?<!\bDr)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bProf)\. +[A-ZА-ЯІЇЄҐ]", note)
    ):
        raise ValueError("describe the change in one plain sentence")
    if not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]):
        raise ValueError("invalid sha256")


def next_version(previous: list[str], kind: str) -> str:
    if kind not in ("rewrite", "correction"):
        raise ValueError("choose correction or rewrite")
    major, minor = max((tuple(map(int, v.split("."))) for v in previous), default=(0, 9))
    return f"{major + 1}.0" if not major or kind == "rewrite" else f"{major}.{minor + 1}"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(data: bytes) -> dict[str, Any]:
    value = json.loads(data.decode(), object_pairs_hook=unique_fields)
    if not isinstance(value, dict):
        raise ValueError("expected an object")
    return value


def _encode(data: dict[str, Any]) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def _path(root: Path, rel: Path) -> Path:
    if rel.is_absolute() or ".." in rel.parts or (root / rel).resolve() != root.resolve() / rel:
        raise ValueError(f"unsafe edition path: {rel}")
    return root / rel


def _git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root, timeout=30)


def _proofs(root: Path, page: str) -> tuple[set[Path], set[Path]]:
    """Only proof files specific to this page may move. Shared inputs are comparison-only."""
    workflow = teacher.workflow_path_for_page(page, root).relative_to(root)
    track, slug = page.split("/")
    shared = {
        workflow,
        Path("site/src/trail-post/shell/TrailPostShell.astro"),
        Path(
            "site/src/trail-post/frame/TrailPostA1Frame.astro"
            if track == "a1"
            else "site/src/trail-post/shell/StoryReader.astro"
        ),
    }
    if track == "bio":
        shared.update(Path("site/src/data/bio") / name for name in ("series.json", "people.json", "timeline.json"))
    elif track == "hist":
        shared.add(Path("site/src/data/history/eras.json"))
    proofs = set()
    templates = []
    for step in _json(_path(root, workflow).read_bytes())["steps"]:
        if step["id"] != "version":
            proof = step["proof"]
            templates.extend([proof.get("path"), *proof.get("paths", [])])
    for template in templates:
        if not template:
            continue
        name, err = teacher._resolve_step_proof_path(template, page, root)
        if not name or err:
            raise ValueError(err or "missing proof path")
        path = Path(name)
        if "{slug}" not in template:
            shared.add(path)
        elif name.startswith(("plans/", "site/src/data/language-checks/", "site/src/data/source-checks/")):
            if slug not in path.parts and path.stem != slug and f"{slug}-sources" not in path.parts:
                raise ValueError("foreign proof")
            proofs.add(path)
    return proofs, shared


def _person(value: Any) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError("invalid biography person")
    return value


def _life_navigation(root: Path, ref: str | None, person: int, series: dict[str, Any]) -> dict[str, Any]:
    """Mirror loadPublished and storyNeighbours: only published entries count towards page numbers."""
    entries = teacher.BIO_DIR_REL
    if ref:
        names = _git(root, "ls-tree", "-z", "--name-only", "--end-of-options", ref, "--", f"{entries}/")
        folders = [Path(name.decode()) for name in names.split(b"\0") if name]
    else:
        folders = [path.relative_to(root) for path in _path(root, entries).iterdir()]

    def read(path: Path) -> bytes:
        return _git(root, "show", f"{ref}:{path}") if ref else _path(root, path).read_bytes()

    published = {}
    for folder in folders:
        story = _json(read(folder / "entry.json"))
        if story.get("published") is False:
            continue
        if story.get("published") is not True:
            raise ValueError("unknown biography publication state")
        n = _person(story.get("person"))
        if n in published or not isinstance(story.get("title"), str) or not story["title"].strip():
            raise ValueError("ambiguous biography entry")
        published[n] = (folder.name, story)

    order = series.get("order")
    if not isinstance(order, list) or len({_person(n) for n in order}) != len(order):
        raise ValueError("invalid biography order")
    if person not in published or published.keys() - set(order):
        raise ValueError("missing biography in series")
    visible = [n for n in order if n in published]
    i = visible.index(person)
    neighbours = [(n, published[n][0], published[n][1]["title"]) for n in visible[max(0, i - 1) : i + 2]]
    after = visible[i + 1] if i + 1 < len(visible) else None
    navigation: dict[str, Any] = {"number": i + 1, "neighbours": neighbours}
    if after is not None:
        # NextPage also shows a thumbnail made from the next life's opening picture.
        slug, story = published[after]
        opening = story.get("opening")
        file = opening.get("file") if isinstance(opening, dict) else None
        if not isinstance(file, str) or not re.fullmatch("[a-z0-9-]+", file):
            raise ValueError("missing biography thumbnail source")
        navigation["thumbnail"] = _sha(read(entries / slug / f"{file}.webp"))

    passages = series.get("passages", [])
    if not isinstance(passages, list):
        raise ValueError("invalid biography passages")
    for passage in passages:
        if not isinstance(passage, dict):
            raise ValueError("invalid biography passage")
        if (_person(passage.get("from")), _person(passage.get("to"))) == (person, after):
            body = passage.get("body")
            if "body" in navigation or not isinstance(body, list) or not body or not all(
                isinstance(s, str) and s for s in body
            ):
                raise ValueError("ambiguous biography passage")
            navigation["body"] = body
    return navigation


def _life_shared(root: Path, page: str, ref: str | None, data: dict[Path, bytes]) -> dict[str, str]:
    """Only promotion compares the rows for one life. Archives keep their whole-file hashes."""
    bio = teacher.BIO_DIR_REL.parent
    people, timeline, series = (bio / name for name in ("people.json", "timeline.json", "series.json"))
    if not {people, timeline, series} <= data.keys():
        raise ValueError("missing biography catalog")
    raw = data.get(story_source_path(page, root).relative_to(root))
    if not raw or not raw.strip():
        raise ValueError("no proof for publish")
    person = _person(_json(raw).get("person"))

    def row_digest(rows: Any) -> str:
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise ValueError("invalid biography rows")
        matches = [r for r in rows if _person(r.get("n")) == person]
        if len(matches) != 1:
            raise ValueError("expected one biography row")
        return _canonical_sha(matches[0])

    return {
        str(people): row_digest(json.loads(data[people].decode(), object_pairs_hook=unique_fields)),
        str(timeline): row_digest(_json(data[timeline]).get("dates")),
        str(series): _canonical_sha(_life_navigation(root, ref, person, _json(data[series]))),
    }


def _snapshot(
    root: Path, page: str, ref: str | None = None, *, promotion: bool = False
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Read the whole page and its workflow proofs together, including files since removed."""
    proofs, shared = _proofs(root, page)
    roots = directories(root, page)
    names = proofs | shared | {teacher.waiting_path(root).relative_to(root)}
    if ref:
        listed = _git(root, "ls-tree", "-rz", "--end-of-options", ref, "--", *map(str, names | set(roots)))
        data = {}
        for item in listed.split(b"\0"):
            if not item:
                continue
            meta, name = item.split(b"\t", 1)
            if not meta.startswith(b"100644 blob "):
                raise ValueError("unsupported edition file")
            data[Path(name.decode())] = _git(root, "cat-file", "blob", meta.split()[-1].decode())
    else:
        data = {p: _path(root, p).read_bytes() for p in names | set(inputs(root, page)) if _path(root, p).is_file()}
    waiting = data.pop(teacher.waiting_path(root).relative_to(root), b"{}")
    hashes = {str(p): _sha(b) for p, b in sorted(data.items())}
    own = {p: h for p, h in hashes.items() if any(folder in Path(p).parents for folder in roots)}
    if not own:
        raise ValueError("empty edition")
    if promotion and page.startswith("bio/"):
        hashes.update(_life_shared(root, page, ref, data))
    digest = _sha(json.dumps([page, own], separators=(",", ":")).encode())
    manifest = {
        "schema": "page-bundle.v1",
        "page": page,
        "sha256": digest,
        "files": {p: h for p, h in hashes.items() if Path(p) not in shared},
        "shared": {p: h for p, h in hashes.items() if Path(p) in shared},
        "baseline": _json(waiting).get(page),
    }
    return manifest, {hashes[str(p)]: b for p, b in data.items() if p not in shared}


def _manifest(page: str, digest: str, bundle: str | None = None) -> Path:
    if not PAGE.fullmatch(page) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("invalid edition identity")
    if bundle is not None and not re.fullmatch("[a-f0-9]{64}", bundle):
        raise ValueError("invalid bundle digest")
    return INDEX / page / digest / (f"{bundle}.json" if bundle else "manifest.json")


def _previous(root: Path, page: str, row: dict[str, Any], ref: str) -> tuple[dict[str, Any], dict[str, bytes]]:
    manifest, blobs = _snapshot(root, page, ref)
    digest = row["sha256"]
    if manifest["sha256"] != digest:
        raise ValueError("base does not contain this edition")
    saved = _manifest(page, digest)
    if (
        manifest["baseline"] is None
        and f"plans/teacher-reads/{page}.json" not in manifest["files"]
        and _git(root, "ls-tree", "--end-of-options", ref, "--", str(saved))
    ):
        manifest["baseline"] = _json(_git(root, "show", f"{ref}:{saved}"))["baseline"]
    return manifest, blobs


def _archive(root: Path, page: str, row: dict[str, Any]) -> tuple[dict[str, Any], dict[Path, bytes]]:
    manifest, blobs = _previous(root, page, row, "HEAD")
    former = _former(row)
    saved = _manifest(page, row["sha256"])
    raw = _encode(manifest)
    # A new live check or reading can follow a restore. Keep both sets of receipts.
    if _path(root, saved).exists() and _path(root, saved).read_bytes() != raw:
        former["bundle_sha256"] = _sha(raw)
        saved = _manifest(page, row["sha256"], former["bundle_sha256"])
    writes = {INDEX / "blobs" / key: data for key, data in blobs.items()}
    writes[saved] = raw
    return former, writes


def _load(root: Path, page: str, digest: str, bundle: str | None = None) -> tuple[dict[str, Any], dict[Path, bytes]]:
    raw = _path(root, _manifest(page, digest, bundle)).read_bytes()
    if bundle and _sha(raw) != bundle:
        raise ValueError("damaged receipt manifest")
    meta = _json(raw)
    if (
        set(meta) != {"schema", "page", "sha256", "files", "shared", "baseline"}
        or meta["schema"] != "page-bundle.v1"
        or meta["page"] != page
        or meta["sha256"] != digest
        or not isinstance(meta["files"], dict)
        or not isinstance(meta["shared"], dict)
    ):
        raise ValueError("invalid archive manifest")
    proofs, _ = _proofs(root, page)
    roots = directories(root, page)
    content = {}
    own = {}
    for name, key in sorted(meta["files"].items()):
        path = Path(name)
        _path(root, path)
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key) or str(path) != name:
            raise ValueError("invalid blob reference")
        if any(folder in path.parents for folder in roots):
            own[name] = key
        elif path not in proofs:
            raise ValueError("foreign file in archive")
        data = _path(root, INDEX / "blobs" / key).read_bytes()
        if _sha(data) != key:
            raise ValueError("damaged archive blob")
        content[path] = data
    if not own or _sha(json.dumps([page, own], separators=(",", ":")).encode()) != digest:
        raise ValueError("archive does not match edition")
    for key in meta["shared"].values():
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("invalid shared input digest")
        if (
            "plans/teacher-reads/before-check.json" in meta["shared"]
            and _sha(_path(root, INDEX / "blobs" / key).read_bytes()) != key
        ):
            raise ValueError("damaged pre-check evidence")
    return meta, content


def _apply(root: Path, writes: dict[Path, bytes], remove: set[Path]) -> None:
    """Preflight every destination, then replace files. Roll back a partial write on I/O failure."""
    previous = {}
    growth = 0
    for path in writes.keys() | remove:
        target = _path(root, path)
        previous[path] = target.read_bytes() if target.exists() else None
        if INDEX in path.parents and path.name != "index.json":
            if previous[path] is not None and previous[path] != writes[path]:
                raise ValueError("cannot replace an archived edition")
            if previous[path] is None:
                growth += len(writes[path])
    if growth > 30_000_000:
        raise ValueError("archive growth exceeds 30 MB; ask the coordinator")
    try:
        for path, data in writes.items():
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        for path in remove:
            (root / path).unlink()
    except OSError:
        for path, old in previous.items():
            if old is not None:
                (root / path).write_bytes(old)
            else:
                (root / path).unlink(missing_ok=True)
        raise


def _index(root: Path, page: str, ref: str | None = None) -> dict[str, Any]:
    path = INDEX / page / "index.json"
    if not PAGE.fullmatch(page):
        raise ValueError("invalid page")
    raw = _git(root, "show", f"{ref}:{path}") if ref else _path(root, path).read_bytes()
    return read_index(raw, page)


def _former(row: dict[str, Any]) -> dict[str, Any]:
    return {**row, "state": "former"}


def _selected(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k not in ("state", "bundle_sha256")}


def public_edition(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """The selected edition with the number that readers see. PageVersion.astro applies the same rule.

    The publisher refuses an A1 lesson until every required step is proved, so its first edition is 1.0 as soon
    as it is public. The index keeps 0.9 for it, because the file is approved before the publisher can prove it.
    """
    row = record["selected"]
    first = not any(r["state"] == "former" and r["version"] in ("0.9", "1.0") for r in record["kept"])
    return {**row, "version": "1.0"} if page.startswith("a1/") and row["version"] == "0.9" and first else row


def _first_lesson(page: str, row: dict[str, Any]) -> bool:
    """A former first edition of a lesson. The publisher's acceptance is its proof, so it carries none itself."""
    return page.startswith("a1/") and row["state"] == "former" and row["version"] == "1.0" and "proof" not in row


def _live(page: str) -> str:
    """The recorded look at the public page. It is the only file here that shows that a lesson was public."""
    return f"plans/teacher-reads/live-checks/{page}.json"


def _was_public(root: Path, page: str, ref: str) -> bool:
    return bool(_git(root, "ls-tree", "--end-of-options", ref, "--", _live(page)))


def _restorable(meta: dict[str, Any]) -> None:
    if teacher.BAD_RECORDING_HASHES.keys() & set(meta["files"].values()):
        raise ValueError("withdrawn recording")
    if not meta["baseline"] and f"plans/teacher-reads/{meta['page']}.json" not in meta["files"]:
        raise ValueError("no prior reading or public baseline")


def switch(root: Path, page: str, digest: str) -> None:
    """Exchange the current edition with a former one from a clean, trusted checkout."""
    if page not in pages(root) or _git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("switch requires a clean checkout and a public page")
    index = _index(root, page, "HEAD")
    target = next((r for r in index["kept"] if r["sha256"] == digest and r["state"] == "former"), None)
    if not target:
        raise ValueError("not a previously public edition")
    selected, shown = index["selected"], public_edition(page, index)["version"]
    meta, files = _load(root, page, digest, target.get("bundle_sha256"))
    _restorable(meta)
    current, _ = _snapshot(root, page)
    if meta["shared"] != current["shared"]:
        raise ValueError("shared inputs changed; review this edition again")
    writes: dict[Path, bytes] = {}
    index["kept"].remove(target)
    if not selected["version"].startswith("draft of "):
        former, writes = _archive(root, page, selected)
        index["kept"].append({**former, "version": shown})
    index["selected"] = _selected(target)
    if _first_lesson(page, target):
        index["selected"]["version"] = "0.9"  # As it was approved. Readers see 1.0 again.
    writes.update(files)
    writes[INDEX / page / "index.json"] = _encode(index)
    _apply(root, writes, set(map(Path, current["files"])) - files.keys())


def prepare(root: Path, page: str, kind: str, change: str) -> None:
    """Capture the committed edition before recording an edited page."""
    if page not in pages(root):
        raise ValueError("not a public page")
    index = _index(root, page, "HEAD")
    old = index["selected"]
    if index != _index(root, page):
        raise ValueError("uncommitted index changes")
    digest = fingerprint(root, page)
    writes: dict[Path, bytes] = {}
    pending = old["version"].startswith("draft of ")
    changed = digest != old["sha256"]
    shown = public_edition(page, index)["version"]
    unseen = shown != old["version"] and not _was_public(root, page, "HEAD")
    if kind == "first" and not (changed and unseen):
        raise ValueError("first is only for a changed new lesson that was never public")
    if changed and not pending and kind != "first":
        if unseen:
            raise ValueError("record the live check of this lesson first, or use first if it was never public")
        former, writes = _archive(root, page, old)
        index["kept"].append({**former, "version": shown})
    previous = [r["version"] for r in index["kept"] if r["state"] == "former"]
    if kind == "first":
        version = "0.9"
    elif kind in ("draft", "draft-rewrite"):
        if not changed:
            raise ValueError("expected changed page content")
        target = next_version(previous, "rewrite" if kind == "draft-rewrite" else "correction")
        version = "0.9" if target == "1.0" else f"draft of {target}"
    else:
        version = next_version(previous, kind)
        predecessor = "0.9" if version == "1.0" else f"draft of {version}"
        if changed or old["version"] != predecessor:
            raise ValueError("first commit the matching draft")
    index["selected"] = {
        "version": version,
        "date": dt.datetime.now(dt.UTC).date().isoformat(),
        "change": change,
        "sha256": digest,
    }
    if kind not in ("first", "draft", "draft-rewrite"):
        index["selected"]["proof"] = _release(root, page)
    raw = _encode(index)
    read_index(raw, page)
    writes[INDEX / page / "index.json"] = raw
    _apply(root, writes, set())


def _canonical_sha(data: dict[str, Any]) -> str:
    return _sha(json.dumps(data, sort_keys=True, separators=(",", ":")).encode())


def _binding(bundle: dict[str, Any], workflow: dict[str, Any] | None = None) -> str:
    """Bind the page and its pre-publication receipts. Shared files are checked at promotion."""
    files = {path: digest for path, digest in bundle.get("files", {}).items() if path != _live(bundle["page"])}
    if workflow and any(
        step["id"] == "owner_read" and step["required_for_publish"] is False for step in workflow["steps"]
    ):
        files.pop(f"plans/teacher-reads/owner-reads/{bundle['page']}.json", None)
    return _canonical_sha({**bundle, "files": files, "shared": {}})


def _workflow(raw: bytes) -> dict[str, Any]:
    workflow = _json(raw)
    faults, _ = teacher._validate_workflow_dict("workflow", workflow)
    if faults:
        raise ValueError(faults[0])
    return workflow


def _requirements(raw: bytes) -> dict[str, Any]:
    """What a workflow demands before publication, without optional steps, mentions of them and the change log."""
    workflow = _workflow(raw)
    required = {s["id"]: s for s in workflow["steps"] if s.get("required_for_publish") is True}
    steps = []
    for step in required.values():
        step = {**step, "needs": [sid for sid in step.get("needs", []) if sid in required]}
        if "redo" in step:
            repeated = [sid for sid in step["redo"]["invalidates"] if sid in required]
            step["redo"] = {**step["redo"], "invalidates": repeated}
        steps.append(step)
    return {**{k: v for k, v in workflow.items() if k != "removed_steps"}, "steps": steps}


def site_steps(root: Path, page: str, workflow: dict[str, Any], rec: dict[str, Any]) -> set[str]:
    """Steps with a recorded time and a non-empty file here. teacher.check_all judges their order and content."""
    times = rec.get("step_timestamps")
    proved = set()
    for step in workflow["steps"]:
        proof = step["proof"]
        if proof["kind"] not in SITE_PROOFS or not isinstance(proof.get("path"), str) or not isinstance(times, dict):
            continue
        name, err = teacher._resolve_step_proof_path(proof["path"], page, root)
        if err or not name or teacher.parse_utc_timestamp(times.get(step["id"])) is None:
            continue
        file = _path(root, Path(name))
        if file.is_file() and file.read_bytes().strip():
            proved.add(step["id"])
    return proved


def publication_proof(
    publication: dict[str, Any],
    workflow: dict[str, Any],
    page: str,
    rec: dict[str, Any],
    bundle: dict[str, Any],
    site: set[str],
    *,
    published: str | None = None,
) -> dict[str, str]:
    """Bind the publisher's result to the exact inputs. Each step needs the publisher or, for a file, the site."""
    from lu_machinery.api import page_history, page_life

    steps = {s["id"]: s for s in workflow["steps"] if s.get("required_for_publish") is True}
    required = set(steps)
    if page.startswith("bio/") and workflow.get("version") == 2:
        # The publisher proves final_read from the approval of the exact head.
        # Committing a verdict or a publication time would move that head.
        required.add("final_read")
        mandatory = {"draft", "rework", "language_check", "source_check", "repair", "teacher_read"}
    else:
        mandatory = {"teacher_read", "final_read", "publish"}
    if not mandatory <= required or "version" in required:
        raise ValueError("incomplete or circular publication workflow")
    if not teacher._page_requires_owner_read(page, workflow, rec):
        required.discard("owner_read")
    if page.startswith(("bio/", "hist/")) and page_life.predates_requirement(
        published, steps.get("teacher_reread", {}).get("required_since")
    ):
        required.discard("teacher_reread")
    if not isinstance(publication, dict) or not isinstance(publication.get("steps"), dict):
        raise ValueError("missing publisher proof")
    head = publication.get("head")
    if not isinstance(head, str) or not re.fullmatch("[0-9a-f]{40}", head):
        raise ValueError("missing publication head")
    result = page_history.publication_result(head, publication["steps"].items())
    if result != publication:
        raise ValueError("damaged publisher proof")
    if unproved := sorted(sid for sid, state in result["steps"].items() if state != "proved"):
        raise ValueError(f"publisher has not proved {', '.join(unproved)}")
    filed = {s["id"] for s in workflow["steps"] if s["proof"]["kind"] in SITE_PROOFS}
    if missing := required - result["steps"].keys() - (site & filed):
        raise ValueError(f"no proof for {', '.join(sorted(missing))}")
    return {"head": head, "sha256": _canonical_sha(result), "inputs_sha256": _binding(bundle, workflow)}


def _release(root: Path, page: str) -> dict[str, str]:
    """Read the publisher's evidence outside the checkout. The index cannot supply a verdict."""
    from lu_machinery.api import page_history
    from lu_machinery.state_paths import batch_state_dir

    source = teacher.workflow_path_for_page(page, root)
    workflow = teacher._life_workflow(page, root, _workflow(source.read_bytes()))
    rec = _json(teacher.record_path(page, root).read_bytes())
    faults = teacher.validate_record_data(page, rec, whole_life=teacher.new_life(page, root))
    if faults:
        raise ValueError(faults[0])
    try:
        publication = page_history.read(batch_state_dir(), page).get("publication", {})
    except page_history.HistoryError as exc:
        raise ValueError("publication proof unavailable") from exc
    actual, blobs = _snapshot(root, page, promotion=True)
    published = None
    if page.startswith(("bio/", "hist/")):
        story = story_source_path(page, root).relative_to(root).as_posix()
        digest = actual["files"].get(story)
        if not digest or not blobs[digest].strip():
            raise ValueError("no proof for publish")
        entry = _json(blobs[digest])
        if page.startswith("bio/") and workflow.get("version") == 2 and entry.get("published") is not True:
            raise ValueError("the life is still hidden")
        news = entry.get("whats_new")
        if isinstance(news, dict):
            published = news.get("published")
    proof = publication_proof(
        publication, workflow, page, rec, actual, site_steps(root, page, workflow, rec), published=published
    )
    proved, _ = _snapshot(root, page, proof["head"], promotion=True)
    # A later optional step changes the bytes of the workflow, not what this page had to prove.
    name = str(source.relative_to(root))
    if _requirements(source.read_bytes()) == _requirements(_git(root, "show", f"{proof['head']}:{name}")):
        proved["shared"][name] = actual["shared"][name]
    if (
        _binding(actual, workflow) != _binding(proved, workflow)
        or actual["shared"] != proved["shared"]
        or actual["baseline"] is not None
    ):
        raise ValueError("publisher proved a different page or proof set")
    errors, _ = teacher.check_all(root=root, base_ref="origin/main", no_dist=True)
    if errors:
        raise ValueError(errors[0])
    return proof


def _trusted_archive(root: Path, page: str, row: dict[str, Any], ref: str) -> dict[str, Any]:
    manifest = _manifest(page, row["sha256"], row.get("bundle_sha256"))
    try:
        if _git(root, "show", f"{ref}:{manifest}") != _path(root, manifest).read_bytes():
            raise ValueError("restore requires a trusted base manifest")
        meta, _ = _load(root, page, row["sha256"], row.get("bundle_sha256"))
        for key in set(meta["files"].values()):
            if _sha(_git(root, "show", f"{ref}:{INDEX}/blobs/{key}")) != key:
                raise ValueError("damaged archive on base")
    except subprocess.CalledProcessError as exc:
        raise ValueError("missing archive on base") from exc
    _restorable(meta)
    return meta


def restored_story_baseline(root: Path, page: str, ref: str) -> str | None:
    """Prove a retired pre-check entry without putting it back on the waiting list."""
    try:
        selected = _index(root, page)["selected"]
        if selected["version"] != "0.9" or selected["sha256"] != fingerprint(root, page):
            return None
        prior = _index(root, page, ref)
        if prior["selected"] == selected:
            # After the switch lands, the row is selected, not kept. Never allow
            # removing a current reading in favour of an older manifest.
            receipt = teacher.record_path(page, root).relative_to(root)
            if _git(root, "ls-tree", "--end-of-options", ref, "--", str(receipt)):
                return None
            meta = _trusted_archive(root, page, selected, ref)
        else:
            former = next((r for r in prior["kept"] if _selected(r) == selected), None)
            if not former or former["state"] != "former":
                return None
            meta = _check_restored_inputs(root, page, former, ref)
        return teacher.normalize_fingerprint(meta["baseline"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None


def _check_restored_inputs(root: Path, page: str, former: dict[str, Any], ref: str) -> dict[str, Any]:
    meta = _trusted_archive(root, page, former, ref)
    actual, _ = _snapshot(root, page)
    if actual["baseline"] is None:
        actual["baseline"] = meta["baseline"]
    if actual != meta:
        raise ValueError("switch changed archived inputs or proofs")
    return meta


LINK_REPAIRS = Path("plans/link-repairs")
TEXT_REPAIRS = Path("plans/text-repairs")
_A1_LINK_URL = re.compile(r"https://(?:[^()\s]|\([^()\s]*\))+")


def _link_repair_content_path(page: str) -> str:
    if not PAGE.fullmatch(page):
        raise ValueError(f"unsupported link repair page {page!r}")
    kind, slug = page.split("/")
    if kind in ("bio", "hist"):
        return story_source_path(page, ROOT).relative_to(ROOT).as_posix()
    if kind == "a1":
        return f"{A1_LESSONS_DIR_REL}/{slug}/lesson.ts"
    raise ValueError(f"unsupported link repair page {page!r}")


def _reader(root: Path, ref: str | None = None) -> Any:
    from lu_machinery.ops import page_proof

    def raw(rel: str) -> bytes | None:
        if ref:
            listed = _git(root, "ls-tree", "--end-of-options", ref, "--", rel)
            if not listed:
                return None
            if not listed.startswith(b"100644 blob "):
                raise ValueError(f"unsupported file {rel}")
            return _git(root, "show", f"{ref}:{rel}")
        target = _path(root, Path(rel))
        return target.read_bytes() if target.is_file() else None

    return page_proof.Reader(raw, ref)


def _repairs(page: str, reader: Any, folder: Path = LINK_REPAIRS) -> list[dict[str, Any]]:
    from lu_machinery.ops import page_proof

    # A page may have both kinds in turn, so each parser also gets the receipt of the other kind.
    links, texts = (reader.raw(f"{name}/{page}.json") for name in (LINK_REPAIRS, TEXT_REPAIRS))
    if folder == TEXT_REPAIRS:
        return page_proof.parse_text_repairs(page, texts, links) or []
    return page_proof.parse_link_repairs(page, links, texts) or []


def _leads_to(page: str, reader: Any, after: str, digest: str, folder: Path) -> bool:
    """Whether a receipt that ends with ``after`` reaches this edition, if need be through repairs of the other kind."""
    from lu_machinery.ops import page_proof

    other = reader.raw(f"{TEXT_REPAIRS if folder == LINK_REPAIRS else LINK_REPAIRS}/{page}.json")
    return page_proof._bridged(after, digest, other)


def _untouched_proof_paths(page: str) -> tuple[str, ...]:
    from lu_machinery.ops import page_proof

    kind, slug = page.split("/")
    paths = (
        page_proof.RECORD.format(kind=kind, slug=slug),
        f"plans/teacher-reads/owner-reads/{page}.json",
        page_proof.SOURCES.format(kind=kind, slug=slug),
        f"site/src/data/language-checks/{page}.json",
    )
    return (*paths, f"plans/a1-course/lessons/{slug}/receipt.json") if kind == "a1" else paths


class _LinkRepairMismatch(ValueError):
    """Parsed HTML link attributes differ from the literal receipt strings."""


def _diff_story_html_links(old_val: Any, new_val: Any, changed: list[tuple[str, str]]) -> bool:
    """Compare differing story JSON strings with page_proof's HTML parser and DOM differ."""
    from lu_machinery.ops import page_proof, page_state

    if old_val == new_val:
        return True
    if type(old_val) is not type(new_val):
        return False
    if isinstance(old_val, dict):
        return old_val.keys() == new_val.keys() and all(
            _diff_story_html_links(old_val[k], new_val[k], changed) for k in old_val
        )
    if isinstance(old_val, list):
        return len(old_val) == len(new_val) and all(
            _diff_story_html_links(a, b, changed) for a, b in zip(old_val, new_val, strict=True)
        )
    if not isinstance(old_val, str):
        return False
    try:
        page_proof._diff_dom(page_proof._parse_built_html(old_val), page_proof._parse_built_html(new_val), changed)
    except page_state.Invalid:
        return False
    return True


def _link_only_source(
    page: str,
    prior_raw: bytes,
    cur_raw: bytes,
    expected: set[tuple[str, str]],
    *,
    explain_mismatch: bool = False,
) -> bool:
    """Apply the publisher's raw source diff plus the site's per-kind link grammar."""
    from lu_machinery.ops import page_proof

    prior_text, cur_text = prior_raw.decode("utf-8"), cur_raw.decode("utf-8")
    if page_proof.diff_listed_outside_links(prior_text, cur_text, expected) != expected:
        return False
    old_toks, new_toks = page_proof._split_source_urls(prior_text), page_proof._split_source_urls(cur_text)
    for idx in range(1, len(old_toks), 2):
        if old_toks[idx] == new_toks[idx]:
            continue
        before, after = old_toks[idx - 1], old_toks[idx + 1]
        if page.startswith("a1/"):
            if not (before.endswith("](") and after.startswith(")")):
                return False
        elif not (page_proof._HTML_HREF_CONTEXT_RE.search(before) and after.startswith(('"', "'", '\\"', "\\'"))):
            return False
    if page.startswith(("bio/", "hist/")):
        old_obj, new_obj = _json(prior_raw), _json(cur_raw)
        if (
            old_obj.get("published") is not True
            or new_obj.get("published") is not True
            or old_obj.get("whats_new") != new_obj.get("whats_new")
        ):
            return False
        changed: list[tuple[str, str]] = []
        if not _diff_story_html_links(old_obj, new_obj, changed):
            return False
        observed = set(changed)
        if observed != expected:
            if explain_mismatch and (missing := sorted(expected - observed)):
                seen_olds = {old for old, _ in observed}
                urls = ", ".join(old if old not in seen_olds else new for old, new in missing)
                if any("&amp;" in old or "&amp;" in new for old, new in missing):
                    raise _LinkRepairMismatch(
                        "an address with &amp; in story HTML needs a new version of the page "
                        f"until the publisher supports it: {urls}"
                    )
                raise _LinkRepairMismatch(f"built HTML link does not match receipt: {urls}")
            return False
    elif not all(_A1_LINK_URL.fullmatch(old) and _A1_LINK_URL.fullmatch(new) for old, new in expected):
        return False
    return True


def _link_repair_ok(
    root: Path,
    page: str,
    before_ref: str,
    row: dict[str, Any],
    cur_meta: dict[str, Any],
    cur_blobs: dict[str, bytes],
    *,
    strict_files: bool,
    before_sha: str | None = None,
) -> bool:
    """Verify a receipt-backed outside-link repair from before_ref to cur_meta using page_proof."""
    from lu_machinery.ops import page_proof

    content_rel = _link_repair_content_path(page)
    prior_read, cur_read = _reader(root, before_ref), _reader(root)
    prior_repairs, cur_repairs = _repairs(page, prior_read), _repairs(page, cur_read)
    if len(cur_repairs) <= len(prior_repairs) or cur_repairs[: len(prior_repairs)] != prior_repairs:
        return False
    added = cur_repairs[len(prior_repairs) :]
    before_meta, before_blobs = _snapshot(root, page, before_ref)
    if (
        (before_sha is not None and before_meta["sha256"] != before_sha)
        or before_meta["sha256"] == cur_meta["sha256"]
        or added[0]["before_sha256"] != before_meta["sha256"]
        or added[-1]["after_sha256"] != cur_meta["sha256"]
        or row["date"] != added[-1]["date"]
        or content_rel not in before_meta["files"]
        or content_rel not in cur_meta["files"]
    ):
        return False
    if strict_files:
        if (
            before_meta["baseline"] != cur_meta["baseline"]
            or {p: h for p, h in before_meta["files"].items() if p != content_rel}
            != {p: h for p, h in cur_meta["files"].items() if p != content_rel}
            or any(prior_read.raw(rel) != cur_read.raw(rel) for rel in _untouched_proof_paths(page))
        ):
            return False
    else:
        restored = {
            **cur_meta,
            "sha256": before_meta["sha256"],
            "files": {**cur_meta["files"], content_rel: before_meta["files"][content_rel]},
        }
        if (
            before_meta["baseline"] is not None
            or not _bound(root, row, before_meta)
            or not _bound(root, row, restored)
        ):
            return False
    expected = page_proof._composed_link_changes(added)
    if not expected:
        return False
    prior_raw = before_blobs[before_meta["files"][content_rel]]
    cur_raw = cur_blobs[cur_meta["files"][content_rel]]
    return _sha(cur_raw) == cur_meta["files"][content_rel] and _link_only_source(
        page, prior_raw, cur_raw, expected, explain_mismatch=True
    )


def _is_link_repair_transition(
    root: Path, page: str, record: dict[str, Any], old: dict[str, Any] | None, ref: str
) -> bool:
    if old is None:
        return False
    row, before = record["selected"], old["selected"]
    if (
        row["sha256"] == before["sha256"]
        or row["version"] != before["version"]
        or row["version"].startswith("draft of ")
        or row.get("proof") != before.get("proof")
        or record["kept"] != old["kept"]
        or row["date"] < before["date"]
    ):
        return False
    try:
        cur_meta, cur_blobs = _snapshot(root, page)
        return cur_meta["sha256"] == row["sha256"] and _link_repair_ok(
            root, page, ref, row, cur_meta, cur_blobs, strict_files=True, before_sha=before["sha256"]
        )
    except _LinkRepairMismatch:
        raise
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def _is_text_repair(root: Path, page: str, record: dict[str, Any], old: dict[str, Any], ref: str) -> bool:
    """Prove a repair of listed sentences since ``ref``. False without a new entry; an entry that does not hold raises.

    The publisher also checks the runs that the entry names and the built page. CI has neither.
    """
    from lu_machinery.ops import page_proof

    prior_read, cur_read = _reader(root, ref), _reader(root)
    prior, repairs = (_repairs(page, reader, TEXT_REPAIRS) for reader in (prior_read, cur_read))
    if len(repairs) <= len(prior):
        return False
    entry = repairs[-1]
    if repairs[:-1] != prior:
        raise ValueError("a text repair appends exactly one entry to its receipt")
    row, before = record["selected"], old["selected"]
    prior_meta, prior_blobs = _snapshot(root, page, ref)
    cur_meta, cur_blobs = _snapshot(root, page)
    if (entry["before_sha256"], entry["after_sha256"]) != (prior_meta["sha256"], cur_meta["sha256"]):
        raise ValueError("the text repair receipt does not lead from the page on the base to this page")
    if (
        {**before, **{key: row[key] for key in ("date", "change", "sha256")}} != row
        or not before["date"] <= row["date"] == entry["date"]
        or row["sha256"] != cur_meta["sha256"]
        or record["kept"] != old["kept"]
    ):
        raise ValueError("a text repair keeps the version and its history, and takes the date of its entry")
    if not page.startswith("bio/") or prior_meta["baseline"] is None or cur_meta["baseline"] is None:
        raise ValueError("a text repair is only for a life in before-check.json")
    story = _link_repair_content_path(page)
    files, prior_files = ({p: h for p, h in meta["files"].items() if p != story} for meta in (cur_meta, prior_meta))
    if files != prior_files or any(
        prior_read.raw(rel) != cur_read.raw(rel) for rel in (*_untouched_proof_paths(page), f"{LINK_REPAIRS}/{page}.json")
    ):
        raise ValueError("a text repair changes no picture, link receipt or other proof")
    page_proof._verify_story_text(
        prior_blobs[prior_meta["files"][story]],
        cur_blobs[cur_meta["files"][story]],
        {item["old"]: item["new"] for item in entry["sentences"]},
    )
    return True


def text_repair_refusal(root: Path, page: str, ref: str) -> str | None:
    """Return why the page is no proven text repair since ``ref``, or None when it is one."""
    try:
        if _is_text_repair(root, page, _index(root, page), _index(root, page, ref), ref):
            return None
        return f"{TEXT_REPAIRS}/{page}.json has no new entry"
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return str(exc)


def is_text_repaired(root: Path, page: str) -> bool:
    """Whether the page stands as its newest text repair left it. Link repairs may have followed."""
    reader = _reader(root)
    repairs = _repairs(page, reader, TEXT_REPAIRS)
    return bool(repairs) and _leads_to(
        page, reader, repairs[-1]["after_sha256"], fingerprint(root, page), TEXT_REPAIRS
    )


def _bound_after_link_repair(
    root: Path,
    row: dict[str, Any],
    bundle: dict[str, Any],
    blobs: dict[str, bytes] | None = None,
) -> bool:
    head = row.get("proof", {}).get("head")
    if not isinstance(head, str) or not re.fullmatch(r"[a-f0-9]{40}", head) or bundle.get("baseline") is not None:
        return False
    page = bundle["page"]
    try:
        content_rel = _link_repair_content_path(page)
        if content_rel not in bundle["files"]:
            return False
        if blobs is None:
            blobs = {bundle["files"][content_rel]: _path(root, Path(content_rel)).read_bytes()}
        return _link_repair_ok(root, page, head, row, bundle, blobs, strict_files=False)
    except _LinkRepairMismatch:
        raise
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def _check_receipt(
    root: Path,
    page: str,
    record: dict[str, Any],
    base_ref: str | None,
    folder: Path,
    *,
    prior_exists: bool,
    is_repair: bool,
) -> None:
    """Validate any present or prior repair receipt of one kind, including on 0.9 and unchanged pages."""
    what = "link repair" if folder == LINK_REPAIRS else "text repair"
    cur_read = _reader(root)
    if cur_read.raw(f"{folder}/{page}.json") is None and not prior_exists:
        return
    cur_repairs = _repairs(page, cur_read, folder)
    if base_ref is not None:
        prior_repairs = _repairs(page, _reader(root, base_ref), folder) if prior_exists else []
        if cur_repairs[: len(prior_repairs)] != prior_repairs:
            raise ValueError(f"{what} receipt changed or removed earlier entries")
        if not is_repair and len(cur_repairs) != len(prior_repairs):
            raise ValueError(f"{what} receipt changed without a valid {what}")
    if cur_repairs:
        known = {record["selected"]["sha256"]} | {
            row["sha256"] for row in record["kept"] if row["state"] == "former"
        }
        if not any(_leads_to(page, cur_read, cur_repairs[-1]["after_sha256"], digest, folder) for digest in known):
            raise ValueError(f"{what} receipt does not match the current or a former edition")


def _bound(root: Path, row: dict[str, Any], bundle: dict[str, Any]) -> bool:
    """Older releases bound the owner receipt. Keep checking those exact bytes after a workflow change."""
    expected = row.get("proof", {}).get("inputs_sha256")
    if not isinstance(expected, str):
        return False
    if expected == _binding(bundle):
        return True
    workflow = _workflow(teacher.workflow_path_for_page(bundle["page"], root).read_bytes())
    return expected == _binding(bundle, workflow)


def _check_binding(root: Path, page: str, row: dict[str, Any]) -> None:
    bundle, blobs = _snapshot(root, page)
    if bundle["baseline"] is not None or (
        not _bound(root, row, bundle) and not _bound_after_link_repair(root, row, bundle, blobs)
    ):
        raise ValueError("missing proof or changed release inputs")


def _valid_final_read_record(page: str, receipt: dict[str, Any]) -> bool:
    """A valid link or an unclaimed story reading. The edition must still pass _check_binding."""
    if receipt.get("page") != page:
        return False
    verdicts = receipt.get("verdicts", {})
    if not isinstance(verdicts, dict):
        return False
    if not page.startswith(("bio/", "hist/")):
        return bool(verdicts.get("final_read"))
    if "final_read" in verdicts:
        return teacher._parse_github_comment_url(verdicts["final_read"]) is not None
    # As in page_proof.final_on_head, the publisher can use the review of this
    # very head only when the teacher record makes no claim of its own.
    times = receipt.get("step_timestamps", {})
    return isinstance(times, dict) and "final_read" not in times


def _transition(
    root: Path, page: str, record: dict[str, Any], old: dict[str, Any] | None, ref: str
) -> Literal["restore", "link_repair", "text_repair", "normal"]:
    """Check history against the trusted tree and classify the transition kind."""
    row = record["selected"]
    before: dict[str, Any] = old["selected"] if old else {}
    kept = old["kept"].copy() if old else []
    changed = before and before["sha256"] != row["sha256"]
    restore = next((r for r in kept if r["sha256"] == row["sha256"]), None)
    pending = row["version"].startswith("draft of ")
    was_pending = before.get("version", "").startswith("draft of ")
    if not pending and row["version"] != "0.9":
        _check_binding(root, page, row)
    if changed and _is_link_repair_transition(root, page, record, old, ref):
        return "link_repair"
    if changed and old and _is_text_repair(root, page, record, old, ref):
        return "text_repair"
    if restore:
        if restore["state"] != "former" or _selected(restore) != (
            public_edition(page, record) if _first_lesson(page, restore) else row
        ):
            raise ValueError("cannot promote a waiting or modified edition")
        kept.remove(restore)
    # A lesson that was corrected before its first publication has no former edition.
    replaced = (
        old is not None
        and row["version"] == "0.9"
        and public_edition(page, old)["version"] != before["version"]
        and not _was_public(root, page, ref)
    )
    if changed and not was_pending and not replaced:
        if len(record["kept"]) <= len(kept):
            raise ValueError("previous edition missing")
        former = record["kept"][len(kept)]
        if old is None or former["state"] != "former" or _selected(former) != public_edition(page, old):
            raise ValueError("previous edition changed")
        expected, _ = _previous(root, page, before, ref)
        saved, _ = _load(root, page, before["sha256"], former.get("bundle_sha256"))
        # A concurrent change to another page can advance a shared catalog on the base.
        if saved != {**expected, "shared": saved["shared"]}:
            raise ValueError("previous edition was not kept intact")
        kept.append(former)
    if record["kept"][: len(kept)] != kept or any(r["state"] != "waiting" for r in record["kept"][len(kept) :]):
        raise ValueError("history changed without an exact exchange")
    for item in record["kept"]:
        meta, content = _load(root, page, item["sha256"], item.get("bundle_sha256"))
        blobs = {meta["files"][str(path)]: data for path, data in content.items()}
        proved = (
            _live(page) in meta["files"]
            if _first_lesson(page, item)
            else (_bound(root, item, meta) or _bound_after_link_repair(root, item, meta, blobs))
        )
        if item["version"] != "0.9" and not proved:
            raise ValueError("unbound proof on kept release")
    if restore:
        _check_restored_inputs(root, page, restore, ref)
        return "restore"
    if before != row:
        previous = [r["version"] for r in kept if r["state"] == "former"]
        targets = {next_version(previous, kind) for kind in ("correction", "rewrite")}
        if pending:
            if not changed or "1.0" in targets or row["version"].removeprefix("draft of ") not in targets:
                raise ValueError("invalid draft target")
        elif row["version"] != "0.9":
            predecessor = "0.9" if row["version"] == "1.0" else f"draft of {row['version']}"
            if changed or row["version"] not in targets or before.get("version") != predecessor:
                raise ValueError("missing draft or skipped release")
        elif before and (before["version"] != "0.9" or "1.0" not in targets):
            raise ValueError("cannot demote a release")
    return "normal"


def is_restored_edition(root: Path, page: str, ref: str) -> bool:
    """Only an exact exchange with a former edition on the base can reuse its proofs."""
    try:
        return _transition(root, page, _index(root, page), _index(root, page, ref), ref) == "restore"
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return False


def check(root: Path, base_ref: str | None = None, *, publication: bool = False) -> tuple[list[str], int]:
    """Collect per-page errors so a missing index cannot hide another page."""
    public = pages(root)
    if not public:
        return ["no public pages found; check the site source checkout"], 0
    previous = set()
    if base_ref:
        tree = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", "--end-of-options", base_ref, "--"]
            + [str(folder) for folder in (INDEX, LINK_REPAIRS, TEXT_REPAIRS)],
            cwd=root,
            timeout=30,
            text=True,
        )
        previous = set(tree.splitlines())
        changed = (
            _git(
                root,
                "diff",
                "--name-only",
                "--no-renames",
                "--diff-filter=MDT",
                "--end-of-options",
                base_ref,
                "--",
                str(INDEX),
            )
            .decode()
            .splitlines()
        )
        if any(not p.endswith("/index.json") for p in changed):
            return ["archived files cannot be changed or removed"], len(public)
    faults = [
        f"{file.parent.relative_to(root / INDEX)}: orphan version record"
        for file in sorted((root / INDEX).rglob("index.json"))
        if file.parent.relative_to(root / INDEX).as_posix() not in public
    ]
    for page in public:
        path = INDEX / page / "index.json"
        try:
            if not PAGE.fullmatch(page):
                raise ValueError("invalid page name")
            file = root / path
            if file.resolve() != root.resolve() / path:
                raise ValueError("linked version record")
            if not file.is_file():
                raise ValueError(f"missing version record {path}")
            record = read_index(file.read_bytes(), page)
            edition = record["selected"]
            if edition["sha256"] != fingerprint(root, page):
                raise ValueError("stale version record: page inputs changed")
            if edition["version"].startswith("draft of "):
                if publication:
                    raise ValueError("unpromoted draft, keep the live edition")
            elif edition["version"] != "0.9":
                receipt = _json(teacher.record_path(page, root).read_bytes())
                if not _valid_final_read_record(page, receipt):
                    raise ValueError("missing final reading for this page")
                if not base_ref:
                    _check_binding(root, page, edition)  # With a base, _transition checks this.
            prior = _index(root, page, base_ref) if base_ref and path.as_posix() in previous else None
            kind = (
                _transition(root, page, record, prior, base_ref)
                if base_ref
                and (teacher.workflow_path_for_page(page, root).exists() or record["kept"] or edition["version"] != "0.9")
                else "normal"
            )
            for folder, repair in ((LINK_REPAIRS, "link_repair"), (TEXT_REPAIRS, "text_repair")):
                _check_receipt(
                    root,
                    page,
                    record,
                    base_ref,
                    folder,
                    prior_exists=f"{folder}/{page}.json" in previous,
                    is_repair=kind == repair,
                )
            if base_ref and kind == "normal" and prior:
                old = prior["selected"]
                if old["sha256"] != edition["sha256"] and (
                    old["date"] > edition["date"]
                    or old["change"] == edition["change"]
                    or (
                        old["date"] == edition["date"]
                        and old["date"] != dt.datetime.now(dt.UTC).date().isoformat()
                        and old["date"] != _commit_day(root, "HEAD", path)
                    )
                ):
                    raise ValueError("update the date and change sentence for this correction")
        except (ValueError, OSError) as exc:
            faults.append(f"{page}: {exc}")
    return faults, len(public)


def _commit_day(root: Path, ref: str, path: Path) -> str:
    """Same-day revisions stay valid when CI runs later."""
    stamp = subprocess.check_output(
        ["git", "log", "-1", "--format=%ct", "--end-of-options", ref, "--", str(path)],
        cwd=root,
        timeout=30,
    )
    return dt.datetime.fromtimestamp(int(stamp), dt.UTC).date().isoformat()


def draft(root: Path, page: str, change: str) -> str:
    """Prepare the initial record for a new page."""
    if page not in pages(root):
        raise ValueError(f"{page}: not a public life or lesson")
    path = root / INDEX / page / "index.json"
    if path.exists():
        raise ValueError("use --prepare for an existing page so its history is preserved")
    edition = {
        "version": "0.9",
        "date": dt.datetime.now(dt.UTC).date().isoformat(),
        "change": change,
        "sha256": fingerprint(root, page),
    }
    record = {"schema": "page-versions.v1", "page": page, "selected": edition, "kept": []}
    text = json.dumps(record, ensure_ascii=False, indent=2)
    read_index(text.encode(), page)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the version of every public life, history lesson and new A1 lesson.\n"
        "Use a complete checkout before publishing. Switch only from a clean, trusted base.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example:
  .venv/bin/python -m scripts.review.page_versions --base-ref origin/main
  .venv/bin/python -m scripts.review.page_versions --prepare a1/lesson-01 correction "We corrected the map."
  .venv/bin/python -m scripts.review.page_versions --switch bio/ivan-franko SHA256
Outputs: check counts or draft JSON. Prepare and switch write the edition, archive and affected page files.
Exit codes: 0 all valid, 1 invalid records, 2 unreadable source or base.
Related: docs/runbooks/page-versions.md, scripts.review.teacher_read, #14750""",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--draft",
        nargs=2,
        metavar=("PAGE", "SENTENCE"),
        help="Print a 0.9 record for a new page and change sentence. The site shows it as 1.0 on a lesson "
        "(e.g. a1/lesson-01, default: check all).",
    )
    mode.add_argument(
        "--base-ref", help="Verify history and proofs against this Git revision (e.g. origin/main, default: HEAD)."
    )
    mode.add_argument(
        "--prepare",
        nargs=3,
        metavar=("PAGE", "KIND", "SENTENCE"),
        help="Keep HEAD and record the edit (draft, draft-rewrite, correction or rewrite; first replaces a new "
        "lesson that was never public). Default: check only.",
    )
    mode.add_argument(
        "--switch",
        nargs=2,
        metavar=("PAGE", "SHA256"),
        help="Restore an exact former edition by its 64-character digest. Default: check only.",
    )
    mode.add_argument("--publication", action="store_true", help="Refuse unpromoted drafts before deploying HEAD.")
    args = parser.parse_args()
    try:
        if args.draft:
            print(draft(ROOT, *args.draft))
            return 0
        if args.prepare:
            prepare(ROOT, *args.prepare)
        if args.switch:
            switch(ROOT, *args.switch)
        faults, count = check(ROOT, args.base_ref or "HEAD", publication=args.publication)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"page versions: cannot read sources or base ({exc})", file=sys.stderr)
        return 2
    for fault in faults:
        print(fault, file=sys.stderr)
    print(f"page versions: {count} public, {len(faults)} errors")
    return int(bool(faults))


if __name__ == "__main__":
    raise SystemExit(main())
