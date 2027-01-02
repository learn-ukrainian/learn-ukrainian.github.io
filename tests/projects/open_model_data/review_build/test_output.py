import os
import stat
from pathlib import Path

import pytest

from scripts.projects.open_model_data.review_build import output
from scripts.projects.open_model_data.review_build.errors import BuildError


@pytest.fixture(autouse=True)
def synthetic_mount(monkeypatch):
    # CI may run on overlay; test a declared synthetic ext4 mount, never bypass
    # the production filesystem check. Its real parser is tested separately.
    monkeypatch.setattr(output, "filesystem", lambda path: "ext4")


def mock_fstat_mode(monkeypatch, path, mode):
    """Expose unsafe metadata for one inode without changing its permissions."""
    expected = path.stat()
    real_fstat = os.fstat

    def fake_fstat(fd):
        info = real_fstat(fd)
        if (info.st_dev, info.st_ino) == (expected.st_dev, expected.st_ino):
            fields = list(info)
            fields[0] = stat.S_IFMT(info.st_mode) | mode
            return os.stat_result(fields)
        return info

    monkeypatch.setattr(os, "fstat", fake_fstat)


def test_private_directories_files_and_read(tmp_path):
    target = tmp_path / "SYNTHETIC-out" / "nested"
    with output.OutputGuard(target) as guard:
        guard.write("C1/records.jsonl", b"SYNTHETIC text\n")
        assert guard.read("C1/records.jsonl") == b"SYNTHETIC text\n"
        guard.write("C1/records.jsonl", b"SYNTHETIC replacement\n")
        assert guard.read("C1/records.jsonl") == b"SYNTHETIC replacement\n"
        for path in (target, target.parent, target / "C1"):
            assert path.stat().st_mode & 0o777 == 0o700
        assert (target / "C1/records.jsonl").stat().st_mode & 0o777 == 0o600
        for name in ("../escape", "/absolute", "a//b", "a/./b", "SYNTHETIC\ntext"):
            with pytest.raises(BuildError, match="output_name"):
                guard.write(name, b"SYNTHETIC")


@pytest.mark.parametrize("entry", ["directory", "worktree-file", "broken-symlink"])
def test_git_ancestor_refusal(tmp_path, entry):
    repo = tmp_path / "SYNTHETIC-repo"
    repo.mkdir()
    git = repo / ".git"
    if entry == "directory":
        git.mkdir()
    elif entry == "worktree-file":
        git.write_text("SYNTHETIC gitdir")
    else:
        git.symlink_to(repo / "SYNTHETIC-missing")
    with pytest.raises(BuildError, match="repository_output"):
        output.OutputGuard(repo / "nested" / "output")
    assert not (repo / "nested").exists()


def test_explicit_repository_private_infra_and_worktree_roots(tmp_path):
    for name in ("SYNTHETIC-repository", "SYNTHETIC-worktree", "SYNTHETIC-infra"):
        protected = tmp_path / name
        with pytest.raises(BuildError, match="repository_output"):
            output.OutputGuard(protected / "output", (protected,))


@pytest.mark.parametrize("position", ["leaf", "ancestor", "before-dotdot"])
def test_symlink_components_refused_before_resolution(tmp_path, position):
    real = tmp_path / "SYNTHETIC-real"
    real.mkdir(mode=0o700)
    link = tmp_path / "SYNTHETIC-link"
    link.symlink_to(real, target_is_directory=True)
    path = link if position == "leaf" else link / "output" if position == "ancestor" else link / ".." / "output"
    with pytest.raises(BuildError, match="symlink_output"):
        output.OutputGuard(path)


@pytest.mark.parametrize("kind", ["filesystem", "mount-unreadable", "acl-unreadable", "mode", "owner", "acl", "access"])
def test_each_guard_refusal(tmp_path, monkeypatch, kind):
    target = tmp_path / "SYNTHETIC-out"
    target.mkdir(mode=0o700)
    if kind == "filesystem":
        monkeypatch.setattr(output, "filesystem", lambda path: "nfs")
    elif kind == "mount-unreadable":

        def fail(path):
            raise PermissionError("SYNTHETIC private text")

        monkeypatch.setattr(output, "filesystem", fail)
    elif kind == "acl-unreadable":
        monkeypatch.setattr(os, "listxattr", lambda fd: (_ for _ in ()).throw(PermissionError("SYNTHETIC")))
    elif kind == "mode":
        mock_fstat_mode(monkeypatch, target, 0o750)
    elif kind == "owner":
        monkeypatch.setattr(os, "getuid", lambda: target.stat().st_uid + 1)
    elif kind == "acl":
        monkeypatch.setattr(os, "listxattr", lambda fd: ["system.posix_acl_access"])
    elif kind == "access":
        monkeypatch.setattr(os, "open", lambda *args, **kwargs: (_ for _ in ()).throw(PermissionError("SYNTHETIC")))
    code = {
        "filesystem": "filesystem_refused",
        "mode": "output_mode",
        "owner": "output_owner",
        "acl": "output_acl",
    }.get(kind, "output_check_unavailable")
    with pytest.raises(BuildError, match=f"^{code}$"):
        output.OutputGuard(target)


@pytest.mark.parametrize(
    "kind",
    ["symlink-file", "hardlink", "file-mode", "file-acl", "dir-as-file", "symlink-dir", "dir-mode", "git-in-child"],
)
def test_descriptor_relative_writes_refuse_unsafe_existing_entries(tmp_path, monkeypatch, kind):
    """Defect class: atomic replacement overwrites symlink, hardlink, wrong-mode, ACL, directory, or repo targets."""
    target = tmp_path / "SYNTHETIC-out"
    with output.OutputGuard(target) as guard:
        child = target / "C1"
        child.mkdir(mode=0o700)
        file = child / "records.jsonl"
        if kind == "symlink-file":
            file.symlink_to(tmp_path / "SYNTHETIC-victim")
        elif kind == "hardlink":
            victim = tmp_path / "SYNTHETIC-victim"
            victim.write_bytes(b"SYNTHETIC untouched")
            os.link(victim, file)
        elif kind == "file-mode":
            guard.write("C1/records.jsonl", b"SYNTHETIC untouched")
            mock_fstat_mode(monkeypatch, file, 0o640)
        elif kind == "file-acl":
            guard.write("C1/records.jsonl", b"SYNTHETIC untouched")
            target_info = file.stat()
            real_listxattr = os.listxattr
            monkeypatch.setattr(
                os,
                "listxattr",
                lambda fd: (
                    ["system.posix_acl_access"]
                    if (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (target_info.st_dev, target_info.st_ino)
                    else real_listxattr(fd)
                ),
            )
        elif kind == "dir-as-file":
            file.mkdir(mode=0o700)
        elif kind == "symlink-dir":
            (target / "alias").symlink_to(child)
        elif kind == "dir-mode":
            mock_fstat_mode(monkeypatch, child, 0o750)
        else:
            (child / ".git").write_text("SYNTHETIC gitdir")
        name = "alias/records.jsonl" if kind == "symlink-dir" else "C1/records.jsonl"
        code = {
            "symlink-file": "output_io",
            "hardlink": "output_file_type",
            "file-mode": "output_file_mode",
            "file-acl": "output_acl",
            "dir-as-file": "output_file_type",
            "symlink-dir": "output_io",
            "dir-mode": "output_mode",
            "git-in-child": "repository_output",
        }[kind]
        with pytest.raises(BuildError, match=f"^{code}$"):
            guard.write(name, b"SYNTHETIC replacement")
        if kind in {"hardlink", "file-mode", "file-acl"}:
            assert file.read_bytes() == b"SYNTHETIC untouched"
        assert not any(p.name.startswith(".tmp.") for p in child.iterdir())


def test_filesystem_parser_longest_mount_and_escaped_path(tmp_path, monkeypatch):
    real_method = Path.read_text
    mount = str(tmp_path).replace(" ", r"\040")
    info = f"1 0 0:1 / / rw - ext4 /dev/SYNTHETIC rw\n2 1 0:2 / {mount} rw - nfs SYNTHETIC rw\n"
    monkeypatch.undo()
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda path, *a, **kw: info if str(path) == "/proc/self/mountinfo" else real_method(path, *a, **kw),
    )
    real_stat = Path.stat
    from types import SimpleNamespace

    monkeypatch.setattr(
        Path,
        "stat",
        lambda path, *a, **kw: (
            SimpleNamespace(st_dev=os.makedev(0, 2), st_mode=0o40700)
            if path == tmp_path
            else SimpleNamespace(st_dev=os.makedev(0, 1), st_mode=0o40750)
            if path == Path("/")
            else real_stat(path, *a, **kw)
        ),
    )
    assert output.filesystem(tmp_path / "output") == "nfs"
    assert output.filesystem(Path("/SYNTHETIC")) == "ext4"
    with pytest.raises(BuildError, match="filesystem_refused"):
        output.OutputGuard(tmp_path / "output")
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: "")
    with pytest.raises(BuildError, match="filesystem_unknown"):
        output.filesystem(tmp_path)


def test_private_umask_is_applied_and_restored_even_on_exception():
    initial = os.umask(0o022)
    try:
        with pytest.raises(ValueError), output.private_umask():
            observed = os.umask(0o077)
            assert observed == 0o077
            raise ValueError("SYNTHETIC failure")
        observed = os.umask(0o022)
        assert observed == 0o022
    finally:
        os.umask(initial)


def test_open_output_cannot_be_moved_into_a_repository(tmp_path):
    target = tmp_path / "SYNTHETIC-out"
    with output.OutputGuard(target) as guard:
        repo = tmp_path / "SYNTHETIC-repo"
        repo.mkdir()
        (repo / ".git").mkdir()
        target.rename(repo / "moved")
        with pytest.raises(BuildError, match="output_path_changed"):
            guard.write("records.jsonl", b"SYNTHETIC private text")
        assert not (repo / "moved/records.jsonl").exists()


def test_repository_marker_added_after_admission_refuses_write(tmp_path):
    target = tmp_path / "SYNTHETIC-out"
    with output.OutputGuard(target) as guard:
        (target / ".git").mkdir()
        with pytest.raises(BuildError, match="repository_output"):
            guard.write("records.jsonl", b"SYNTHETIC private text")
        assert not (target / "records.jsonl").exists()


@pytest.mark.parametrize("scenario", ["stacked", "shadowed", "same-device-stacked", "ambiguous", "no-match"])
def test_mount_resolution_uses_visible_device_and_last_longest_entry(tmp_path, monkeypatch, scenario):
    monkeypatch.undo()
    real_stat = Path.stat
    real_read = Path.read_text
    visible_device = os.makedev(0, 2)
    prefix = str(tmp_path)
    if scenario in {"stacked", "same-device-stacked"}:
        lower = "0:2" if scenario == "same-device-stacked" else "0:1"
        info = f"1 0 {lower} / {prefix} rw - xfs SYNTHETIC rw\n2 0 0:2 / {prefix} rw - cifs SYNTHETIC rw\n"
        path = tmp_path / "out"
    elif scenario == "shadowed":
        (tmp_path / "b").mkdir()
        info = f"1 0 0:1 / {prefix}/b rw - ext4 SYNTHETIC rw\n2 0 0:2 / {prefix} rw - nfs4 SYNTHETIC rw\n"
        path = tmp_path / "b/out"
    elif scenario == "ambiguous":
        info = f"1 0 0:2 / {prefix} rw - ext4 SYNTHETIC rw\n1 0 0:2 / {prefix} rw - xfs SYNTHETIC rw\n"
        path = tmp_path / "out"
    else:
        info = f"1 0 0:1 / {prefix} rw - ext4 SYNTHETIC rw\n"
        path = tmp_path / "out"

    def stat_visible(path, *args, **kwargs):
        info = real_stat(path, *args, **kwargs)
        fields = list(info)
        fields[2] = visible_device
        return os.stat_result(fields)

    monkeypatch.setattr(Path, "stat", stat_visible)
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda path, *a, **kw: info if str(path) == "/proc/self/mountinfo" else real_read(path, *a, **kw),
    )
    code = (
        "filesystem_ambiguous"
        if scenario == "ambiguous"
        else "filesystem_unknown"
        if scenario == "no-match"
        else "filesystem_refused"
    )
    with pytest.raises(BuildError, match=code):
        output.OutputGuard(path)
    assert not path.exists()


@pytest.mark.parametrize("operation", ["write", "read"])
def test_output_io_errors_are_closed_codes(tmp_path, monkeypatch, operation):
    with output.OutputGuard(tmp_path / "SYNTHETIC-out") as guard:
        guard.write("records.jsonl", b"SYNTHETIC")
        monkeypatch.setattr(os, "open", lambda *a, **kw: (_ for _ in ()).throw(PermissionError("SYNTHETIC private")))
        with pytest.raises(BuildError, match="output_io"):
            if operation == "write":
                guard.write("records.jsonl", b"SYNTHETIC new")
            else:
                guard.read("records.jsonl")


@pytest.mark.parametrize("stage", ["write", "fsync-file", "replace", "fsync-dir"])
def test_atomic_write_failure_preserves_existing_file_and_cleans_temp_file(tmp_path, monkeypatch, stage):
    """Defect class: in-place truncation or missing fsync/cleanup corrupts existing output or leaks temp files."""
    target = tmp_path / "SYNTHETIC-out"
    with output.OutputGuard(target) as guard:
        guard.write("C1/records.jsonl", b"SYNTHETIC original\n")
        file = target / "C1" / "records.jsonl"
        with monkeypatch.context() as scoped:
            if stage == "write":
                real_fdopen = os.fdopen

                class FailingStream:
                    def __init__(self, stream):
                        self._stream = stream

                    def write(self, data):
                        self._stream.write(data[:4])
                        self._stream.flush()
                        raise OSError("SYNTHETIC disk full")

                    def flush(self):
                        self._stream.flush()

                    def __enter__(self):
                        self._stream.__enter__()
                        return self

                    def __exit__(self, *args):
                        return self._stream.__exit__(*args)

                scoped.setattr(
                    os,
                    "fdopen",
                    lambda fd, mode="r", *a, **kw: FailingStream(real_fdopen(fd, mode, *a, **kw)),
                )
            elif stage in {"fsync-file", "fsync-dir"}:
                real_fsync = os.fsync
                calls = 0

                def failing_fsync(fd):
                    nonlocal calls
                    calls += 1
                    if (stage == "fsync-file" and calls == 1) or (stage == "fsync-dir" and calls == 2):
                        raise OSError("SYNTHETIC fsync failure")
                    return real_fsync(fd)

                scoped.setattr(os, "fsync", failing_fsync)
            else:
                scoped.setattr(
                    os,
                    "replace",
                    lambda *a, **kw: (_ for _ in ()).throw(OSError("SYNTHETIC replace failure")),
                )
            with pytest.raises(BuildError, match=r"^output_io$"):
                guard.write("C1/records.jsonl", b"SYNTHETIC replacement\n")

        expected = b"SYNTHETIC replacement\n" if stage == "fsync-dir" else b"SYNTHETIC original\n"
        assert file.read_bytes() == expected
        assert guard.read("C1/records.jsonl") == expected
        assert sorted(p.name for p in (target / "C1").iterdir()) == ["records.jsonl"]


def test_unsafe_temp_file_aborts_before_replace_and_leaves_no_file(tmp_path, monkeypatch):
    """Defect class: missing invariant check or cleanup on newly created temp file publishes or leaks an unsafe file."""
    target = tmp_path / "SYNTHETIC-out"
    with output.OutputGuard(target) as guard:
        child = target / "C1"
        child.mkdir(mode=0o700)
        real_listxattr = os.listxattr
        with monkeypatch.context() as scoped:
            scoped.setattr(
                os,
                "listxattr",
                lambda fd: ["system.posix_acl_access"] if stat.S_ISREG(os.fstat(fd).st_mode) else real_listxattr(fd),
            )
            with pytest.raises(BuildError, match=r"^output_acl$"):
                guard.write("C1/records.jsonl", b"SYNTHETIC private\n")
        assert list(child.iterdir()) == []
