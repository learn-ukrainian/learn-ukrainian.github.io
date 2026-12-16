"""A1 trial switch settings loader, writer-structure overlay, and trial stop checks (#13966).

Council decision (#13905 comment 7750386518): one settings file (``scripts/build/fresh/a1_trial.yaml``),
read in one place and passed down. Refused for any level other than ``a1``; requires an explicit end
condition (``expires_at``); Change 3 (``writer_step_freedom``) cannot be enabled without Change 4
(``reviewer_judges_structure``). Lessons outside the named list receive ``None`` so existing rules
and outputs stay byte-identical.
"""

from __future__ import annotations

import copy
import hashlib
import re
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.validate.activity_report import UNSCORED_ACTIVITY_TYPES

SETTINGS_RELATIVE_PATH = Path("scripts/build/fresh/a1_trial.yaml")
SETTINGS_PATH_POSIX = SETTINGS_RELATIVE_PATH.as_posix()

#: Word tiers for Change 2 (planned words). Only ``use_alone`` counts as known later and must appear/be practised.
WORD_TIER_USE_ALONE = "use_alone"
WORD_TIER_USE_WITH_MODEL = "use_with_model"
WORD_TIER_RECOGNISE = "recognise"
VALID_WORD_TIERS = frozenset({WORD_TIER_USE_ALONE, WORD_TIER_USE_WITH_MODEL, WORD_TIER_RECOGNISE})

#: Keys a writer draft must never carry (prevents self-enrolment into trial rules).
FORBIDDEN_DRAFT_TRIAL_KEYS = frozenset({"a1_trial", "a1_trial_sha256", "trial", "trial_mode", "trial_lessons"})

#: Typed failure codes owned by the A1 trial switch.
CODE_CONFIG_INVALID = "a1_trial_config_invalid"
CODE_LEVEL_FORBIDDEN = "a1_trial_level_forbidden"
CODE_EXPIRY_MISSING = "a1_trial_expiry_missing"
CODE_CHANGE3_REQUIRES_CHANGE4 = "a1_trial_change3_requires_change4"
CODE_DUPLICATE_LESSON = "a1_trial_duplicate_lesson"
CODE_DRAFT_FORBIDDEN = "a1_trial_draft_forbidden"
CODE_WRITER_STRUCTURE_FORBIDDEN = "a1_trial_writer_structure_forbidden"
CODE_WRITER_STRUCTURE_INVALID = "a1_trial_writer_structure_invalid"
CODE_PLAN_LOCKED_FIELD = "a1_trial_plan_locked_field"
CODE_FINAL_TASK_MODIFIED = "a1_trial_final_task_modified"
CODE_BROKEN_SOURCE_LINK = "a1_trial_broken_source_link"
CODE_DIALOGUE_LINE_UNRECORDED = "a1_trial_dialogue_line_unrecorded"
CODE_TOO_MANY_UNSCORED = "a1_trial_too_many_unscored_activities"
CODE_UNAIDED_READING_UNTAUGHT_LETTER = "a1_trial_unaided_reading_untaught_letter"
CODE_USE_ALONE_NOT_PRACTISED = "a1_trial_use_alone_not_practised"
CODE_UNMODELLED_SCORED_WORD = "a1_trial_unmodelled_scored_word"
CODE_MISSING_GLOSS = "a1_trial_missing_gloss"
CODE_WORD_UNGLOSSED = "a1_trial_word_unglossed"
CODE_DIALOGUE_TRANSLATION_MISSING = "a1_trial_dialogue_translation_missing"

_TOP_LEVEL_KEYS = frozenset({"schema", "level", "approval_ref", "expires_at", "expired", "changes", "lessons"})
_CHANGE_KEYS = frozenset(
    {"print_with_support", "planned_word_tiers", "writer_step_freedom", "reviewer_judges_structure"}
)
_LESSON_ENTRY_KEYS = frozenset({"slug", "lesson", "role"})
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*\Z")
_STEP_ID_RE = re.compile(r"^s[1-9][0-9]*\Z")
_VALID_STEP_KINDS = frozenset({"teach", "practice", "dialogue", "summary", "checkpoint", "about", "recap"})
_WRITER_STRUCTURE_KEYS = frozenset({"steps", "activities", "consolidation", "dialogue_step"})
_ALLOWLIST_LABEL_RE = re.compile(r"^plan (?P<level>[a-z0-9-]+)/(?P<slug>[a-z0-9-]+) lesson (?P<lesson>[1-9][0-9]*)\Z")
_ACTIVE_TRIAL_SETTINGS: ContextVar[A1TrialSettings | None] = ContextVar("_ACTIVE_TRIAL_SETTINGS", default=None)


class A1TrialConfigError(ValueError):
    """Raised when ``a1_trial.yaml`` fails closed validation."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(f"{code}: {message}")


class A1TrialStructureError(ValueError):
    """Raised when a trial writer's step/activity structure fails closed validation."""

    def __init__(self, code: str, message: str, *, layer: str = "writer"):
        self.code = code
        self.layer = layer
        super().__init__(f"{code}: {message}")


class _UniqueKeySafeLoader(yaml.SafeLoader):
    """YAML SafeLoader that rejects duplicate mapping keys."""


def _construct_unique_mapping(loader: _UniqueKeySafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            present = key in mapping
        except TypeError as err:
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"unhashable YAML key {key!r}") from err
        if present:
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"duplicate YAML key {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeySafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping)


@dataclass(frozen=True)
class A1TrialLesson:
    """Resolved A1 trial settings for one active trial lesson."""

    slug: str
    lesson: int
    role: str
    path: str
    sha256: str
    approval_ref: str
    expires_at: str
    print_with_support: bool
    planned_word_tiers: bool
    writer_step_freedom: bool
    reviewer_judges_structure: bool

    def to_pin(self) -> dict[str, Any]:
        """Deterministic input pin stored inside the lesson slice and gate report."""
        return {
            "path": self.path,
            "sha256": self.sha256,
            "role": self.role,
            "approval_ref": self.approval_ref,
            "expires_at": self.expires_at,
            "changes": {
                "print_with_support": self.print_with_support,
                "planned_word_tiers": self.planned_word_tiers,
                "writer_step_freedom": self.writer_step_freedom,
                "reviewer_judges_structure": self.reviewer_judges_structure,
            },
        }


@dataclass(frozen=True)
class A1TrialSettings:
    """Validated A1 trial switch loaded once from ``a1_trial.yaml``."""

    path: str
    sha256: str
    level: str
    approval_ref: str
    expires_at: str
    expired: bool
    print_with_support: bool
    planned_word_tiers: bool
    writer_step_freedom: bool
    reviewer_judges_structure: bool
    lessons: tuple[tuple[str, int, str], ...]

    def lesson_for(self, level: str, slug: str, lesson_n: int) -> A1TrialLesson | None:
        """Return active trial settings for ``(level, slug, lesson_n)``, or ``None`` if outside the trial."""
        if self.expired or level.lower() != "a1" or type(lesson_n) is not int:
            return None
        for entry_slug, entry_lesson, role in self.lessons:
            if entry_slug == slug and entry_lesson == lesson_n:
                return A1TrialLesson(
                    slug=entry_slug,
                    lesson=entry_lesson,
                    role=role,
                    path=self.path,
                    sha256=self.sha256,
                    approval_ref=self.approval_ref,
                    expires_at=self.expires_at,
                    print_with_support=self.print_with_support,
                    planned_word_tiers=self.planned_word_tiers,
                    writer_step_freedom=self.writer_step_freedom,
                    reviewer_judges_structure=self.reviewer_judges_structure,
                )
        return None

    def lessons_for_module(self, level: str, slug: str) -> dict[int, A1TrialLesson]:
        """Map lesson number -> active ``A1TrialLesson`` for one module."""
        if self.expired or level.lower() != "a1":
            return {}
        out: dict[int, A1TrialLesson] = {}
        for entry_slug, entry_lesson, _role in self.lessons:
            if entry_slug == slug:
                resolved = self.lesson_for(level, slug, entry_lesson)
                if resolved is not None:
                    out[entry_lesson] = resolved
        return out


def _checked_settings_path(repo_root: Path, path: Path | None) -> tuple[Path, str]:
    try:
        root = repo_root.resolve()
        target = path if path is not None else root / SETTINGS_RELATIVE_PATH
        if target.is_symlink():
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"settings file must not be a symlink: {target}")
        resolved = target.resolve()
    except A1TrialConfigError:
        raise
    except (OSError, RuntimeError) as err:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"cannot resolve settings path: {err}") from err
    if path is None:
        if not resolved.is_relative_to(root):
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"settings path escapes repo root: {target}")
        cur = target
        while cur != root and cur != cur.parent:
            if cur.is_symlink():
                raise A1TrialConfigError(CODE_CONFIG_INVALID, f"settings path traverses a symlink: {cur}")
            cur = cur.parent
        rel = resolved.relative_to(root).as_posix()
    else:
        rel = resolved.relative_to(root).as_posix() if resolved.is_relative_to(root) else SETTINGS_PATH_POSIX
    return resolved, rel


def parse_a1_trial_bytes(raw: bytes, *, path: str = SETTINGS_PATH_POSIX) -> A1TrialSettings:
    """Parse and fail-closed validate raw YAML bytes of ``a1_trial.yaml``."""
    digest = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
        data = yaml.load(text, Loader=_UniqueKeySafeLoader)
    except A1TrialConfigError:
        raise
    except (UnicodeDecodeError, yaml.YAMLError) as err:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"invalid YAML in {path}: {err}") from err
    if not isinstance(data, dict):
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"{path} must be a YAML mapping")
    extra = set(data) - _TOP_LEVEL_KEYS
    missing = _TOP_LEVEL_KEYS - set(data)
    if extra or missing:
        raise A1TrialConfigError(
            CODE_CONFIG_INVALID,
            f"{path} keys invalid (missing={sorted(missing, key=str)}, extra={sorted(extra, key=str)})",
        )
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"schema must be integer 1, got {data['schema']!r}")
    level = data["level"]
    if not isinstance(level, str) or level != "a1":
        raise A1TrialConfigError(
            CODE_LEVEL_FORBIDDEN,
            f"A1 trial switch is refused for level {level!r}; only 'a1' is permitted",
        )
    approval_ref = data["approval_ref"]
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        raise A1TrialConfigError(CODE_CONFIG_INVALID, "approval_ref must be a non-empty string")
    expires_at = data["expires_at"]
    if not isinstance(expires_at, str) or not expires_at.strip():
        raise A1TrialConfigError(CODE_EXPIRY_MISSING, "expires_at end condition is required and must be non-empty")
    expired = data["expired"]
    if type(expired) is not bool:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, "expired must be a boolean")

    changes = data["changes"]
    if not isinstance(changes, dict) or set(changes) != _CHANGE_KEYS:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"changes must define exactly {sorted(_CHANGE_KEYS)}")
    for key in _CHANGE_KEYS:
        if type(changes[key]) is not bool:
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"changes.{key} must be a boolean")
    if changes["writer_step_freedom"] and not changes["reviewer_judges_structure"]:
        raise A1TrialConfigError(
            CODE_CHANGE3_REQUIRES_CHANGE4,
            "Change 3 (writer_step_freedom) cannot be enabled without Change 4 (reviewer_judges_structure)",
        )

    raw_lessons = data["lessons"]
    if not isinstance(raw_lessons, list) or not raw_lessons:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, "lessons must be a non-empty list")
    parsed_lessons: list[tuple[str, int, str]] = []
    seen: set[tuple[str, int]] = set()
    for idx, item in enumerate(raw_lessons):
        if not isinstance(item, dict) or set(item) != _LESSON_ENTRY_KEYS:
            raise A1TrialConfigError(
                CODE_CONFIG_INVALID,
                f"lessons[{idx}] must define exactly {sorted(_LESSON_ENTRY_KEYS)}",
            )
        slug = item["slug"]
        lesson_n = item["lesson"]
        role = item["role"]
        if not isinstance(slug, str) or not _SLUG_RE.fullmatch(slug):
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"lessons[{idx}].slug is invalid: {slug!r}")
        if type(lesson_n) is not int or lesson_n < 1:
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"lessons[{idx}].lesson must be a positive integer")
        if not isinstance(role, str) or not role.strip():
            raise A1TrialConfigError(CODE_CONFIG_INVALID, f"lessons[{idx}].role must be a non-empty string")
        lesson_key = (slug, lesson_n)
        if lesson_key in seen:
            raise A1TrialConfigError(CODE_DUPLICATE_LESSON, f"duplicate trial lesson {slug} lesson {lesson_n}")
        seen.add(lesson_key)
        parsed_lessons.append((slug, lesson_n, role.strip()))

    return A1TrialSettings(
        path=path,
        sha256=digest,
        level=level,
        approval_ref=approval_ref.strip(),
        expires_at=expires_at.strip(),
        expired=expired,
        print_with_support=changes["print_with_support"],
        planned_word_tiers=changes["planned_word_tiers"],
        writer_step_freedom=changes["writer_step_freedom"],
        reviewer_judges_structure=changes["reviewer_judges_structure"],
        lessons=tuple(parsed_lessons),
    )


def load_a1_trial(
    repo_root: Path,
    *,
    path: Path | None = None,
    read: Callable[[Path], bytes] = Path.read_bytes,
) -> A1TrialSettings | None:
    """Load ``scripts/build/fresh/a1_trial.yaml`` from ``repo_root``.

    Returns ``None`` only when ``path`` is omitted and the default file does not exist
    (for isolated test trees that do not install the trial switch). Any explicit missing path,
    symlink, malformed file, non-A1 level, missing expiry, or invalid change coupling fails closed.
    """
    resolved, rel = _checked_settings_path(repo_root, path)
    if path is None and not resolved.exists():
        return None
    if not resolved.is_file():
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"settings file not found: {resolved}")
    try:
        raw = read(resolved)
    except FileNotFoundError:
        if path is None:
            return None
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"settings file not found: {resolved}") from None
    except OSError as err:
        raise A1TrialConfigError(CODE_CONFIG_INVALID, f"cannot read {resolved}: {err}") from err
    return parse_a1_trial_bytes(raw, path=rel)


@contextmanager
def active_trial_context(settings: A1TrialSettings | None):
    """Bind active trial settings for lower-level resolver checks (such as ``classify.py``)."""
    token = _ACTIVE_TRIAL_SETTINGS.set(settings)
    try:
        yield settings
    finally:
        _ACTIVE_TRIAL_SETTINGS.reset(token)


def allows_untaught_letters_for_label(label: str) -> bool:
    """Return True iff the active trial context enables ``print_with_support`` for ``allowlist.label``."""
    settings = _ACTIVE_TRIAL_SETTINGS.get()
    if settings is None or settings.expired or not settings.print_with_support:
        return False
    match = _ALLOWLIST_LABEL_RE.fullmatch(label or "")
    if match is None:
        return False
    lesson = settings.lesson_for(match["level"], match["slug"], int(match["lesson"]))
    return lesson is not None and lesson.print_with_support


def refuse_draft_trial_keys(draft: Mapping[str, Any]) -> str | None:
    """Return an error reason if the writer draft attempts to declare or modify trial settings."""
    if not isinstance(draft, Mapping):
        return None
    bad_top = sorted(FORBIDDEN_DRAFT_TRIAL_KEYS & set(draft.keys()))
    if bad_top:
        return f"{CODE_DRAFT_FORBIDDEN}: writer draft may not set trial keys {bad_top}"
    inputs = draft.get("inputs")
    if isinstance(inputs, Mapping):
        bad_inputs = sorted(FORBIDDEN_DRAFT_TRIAL_KEYS & set(inputs.keys()))
        if bad_inputs:
            return f"{CODE_DRAFT_FORBIDDEN}: writer draft inputs may not set trial keys {bad_inputs}"
    return None


def word_tier(item: Any, *, group: str) -> str:
    """Return the Change-2 word tier (``use_alone``, ``use_with_model``, or ``recognise``).

    Existing plans without an explicit tier map ``core`` -> ``use_alone`` and ``incidental`` -> ``recognise``.
    An explicit ``tier`` on a vocabulary item is validated fail-closed.
    """
    if isinstance(item, Mapping):
        raw = item.get("tier")
        if raw is not None:
            if not isinstance(raw, str) or raw not in VALID_WORD_TIERS:
                raise A1TrialConfigError(
                    CODE_CONFIG_INVALID,
                    f"invalid vocabulary tier {raw!r}; expected one of {sorted(VALID_WORD_TIERS)}",
                )
            return raw
    return WORD_TIER_USE_ALONE if group == "core" else WORD_TIER_RECOGNISE


def is_use_alone_word(item: Any, *, group: str = "core") -> bool:
    """Only ``use_alone`` words must appear, be practised, and count as known in later lessons."""
    return word_tier(item, group=group) == WORD_TIER_USE_ALONE


def _pack_record_ids(pack: Mapping[str, Any]) -> set[str]:
    ids: set[str] = set()
    for section in ("texts", "exercises", "examples", "errors", "notes", "videos", "standard", "images"):
        for rec in pack.get(section) or []:
            if isinstance(rec, Mapping) and isinstance(rec.get("id"), str):
                ids.add(rec["id"])
    return ids


def writer_structure_path(state_dir: Path, lesson_n: int) -> Path:
    return state_dir / f"lesson-{lesson_n}.steps.yaml"


def parse_writer_structure_bytes(raw: bytes, *, name: str = "steps.yaml") -> dict[str, Any]:
    """Parse and type-check Change-3 ``lesson-<n>.steps.yaml`` bytes, failing closed."""
    try:
        text = raw.decode("utf-8")
        data = yaml.load(text, Loader=_UniqueKeySafeLoader)
    except (UnicodeDecodeError, yaml.YAMLError, A1TrialConfigError) as err:
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"cannot parse {name}: {err}") from err
    if not isinstance(data, dict):
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"{name} must be a YAML mapping")
    return data


def load_writer_structure(state_dir: Path, lesson_n: int) -> dict[str, Any] | None:
    """Load optional Change-3 ``lesson-<n>.steps.yaml`` from ``state_dir`` if present."""
    path = writer_structure_path(state_dir, lesson_n)
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"invalid writer structure file: {path.name}")
    try:
        raw = path.read_bytes()
    except OSError as err:
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"cannot read {path.name}: {err}") from err
    return parse_writer_structure_bytes(raw, name=path.name)


def _validate_string_list(value: Any, *, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"{field} must be a list of strings")
    return list(value)


def apply_writer_structure(
    lesson: Mapping[str, Any],
    writer_structure: Mapping[str, Any],
    *,
    level: str,
    pack: Mapping[str, Any],
    trial: A1TrialLesson | None,
    allowed_activity_types: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """Overlay a trial writer's step/activity list onto a copy of the plan lesson (Change 3).

    Keeps Check 3 unchanged by letting the trial writer supply the step/activity list Check 3
    compares the draft against, while locking the approved plan's ``job``, ``kind``, ``title``,
    ``inventory`` (and the union of step ``introduces``), ``videos``, closing ``task``, and
    ``learner_reads`` declarations.
    """
    if trial is None or not trial.writer_step_freedom:
        raise A1TrialStructureError(
            CODE_WRITER_STRUCTURE_FORBIDDEN,
            "writer step/activity structure overrides are only permitted for active A1 trial lessons "
            "with writer_step_freedom enabled",
        )
    if not trial.reviewer_judges_structure:
        raise A1TrialStructureError(
            CODE_CHANGE3_REQUIRES_CHANGE4,
            "Change 3 (writer_step_freedom) cannot run without Change 4 (reviewer_judges_structure)",
            layer="engine",
        )
    if not isinstance(writer_structure, Mapping):
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "writer_structure must be a mapping")
    extra_keys = sorted(set(writer_structure.keys()) - _WRITER_STRUCTURE_KEYS, key=str)
    if extra_keys:
        raise A1TrialStructureError(
            CODE_PLAN_LOCKED_FIELD,
            f"writer_structure cannot override locked plan fields: {extra_keys}",
        )

    effective = copy.deepcopy(dict(lesson))
    is_about = effective.get("kind") == "about"
    pack_ids = _pack_record_ids(pack)

    # Compute the locked plan's step-introduction union (letters, grammar, vocabulary) and closing tasks.
    plan_intro: dict[str, set[str]] = {"letters": set(), "grammar": set(), "vocabulary": set()}
    for p_step in effective.get("steps") or []:
        if not isinstance(p_step, Mapping):
            continue
        p_intro = p_step.get("introduces")
        if isinstance(p_intro, Mapping):
            for field in ("letters", "grammar", "vocabulary"):
                for item in p_intro.get(field) or []:
                    if isinstance(item, str):
                        plan_intro[field].add(item)
    plan_tasks = [
        copy.deepcopy(step["task"])
        for step in effective.get("steps") or []
        if isinstance(step, Mapping) and step.get("task") is not None
    ]

    # Validate and apply steps.
    raw_steps = writer_structure.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "writer_structure.steps must be a non-empty list")
    seen_step_ids: set[str] = set()
    new_steps: list[dict[str, Any]] = []
    preserved_tasks: list[Any] = []
    writer_intro: dict[str, set[str]] = {"letters": set(), "grammar": set(), "vocabulary": set()}
    for idx, step in enumerate(raw_steps):
        if not isinstance(step, Mapping):
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"steps[{idx}] must be a mapping")
        sid = step.get("id")
        if not isinstance(sid, str) or not _STEP_ID_RE.fullmatch(sid):
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"steps[{idx}].id invalid: {sid!r}")
        if sid in seen_step_ids:
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"duplicate step id {sid!r}")
        seen_step_ids.add(sid)
        kind = step.get("kind", "teach")
        if not isinstance(kind, str) or kind not in _VALID_STEP_KINDS:
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"steps[{idx}].kind invalid: {kind!r}")
        raw_evidence = step.get("evidence")
        evidence = _validate_string_list(raw_evidence, field=f"step {sid} evidence")
        for ref in evidence:
            if ref not in pack_ids:
                raise A1TrialStructureError(
                    CODE_BROKEN_SOURCE_LINK,
                    f"step {sid} cites unknown pack record {ref!r}",
                )
        raw_intro = step.get("introduces")
        if raw_intro is not None:
            if not isinstance(raw_intro, Mapping):
                raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"step {sid} introduces must be a mapping")
            extra_intro = sorted(set(raw_intro.keys()) - {"letters", "grammar", "vocabulary"}, key=str)
            if extra_intro:
                raise A1TrialStructureError(
                    CODE_WRITER_STRUCTURE_INVALID, f"step {sid} introduces has unknown keys: {extra_intro}"
                )
            for field in ("letters", "grammar", "vocabulary"):
                vals = _validate_string_list(raw_intro.get(field), field=f"step {sid} introduces.{field}")
                if field == "letters" and vals and kind != "teach":
                    raise A1TrialStructureError(
                        CODE_PLAN_LOCKED_FIELD,
                        f"step {sid} (kind={kind!r}) may not introduce letters; only teach steps may introduce letters",
                    )
                writer_intro[field].update(vals)
        raw_uses = step.get("uses")
        if raw_uses is not None:
            if not isinstance(raw_uses, Mapping):
                raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"step {sid} uses must be a mapping")
            extra_uses = sorted(set(raw_uses.keys()) - {"grammar", "vocabulary"}, key=str)
            if extra_uses:
                raise A1TrialStructureError(
                    CODE_WRITER_STRUCTURE_INVALID, f"step {sid} uses has unknown keys: {extra_uses}"
                )
            for field in ("grammar", "vocabulary"):
                _validate_string_list(raw_uses.get(field), field=f"step {sid} uses.{field}")
        step_copy = copy.deepcopy(dict(step))
        step_copy["kind"] = kind
        step_copy["evidence"] = evidence
        if (
            "practice" in step_copy
            and step_copy["practice"] is not None
            and (
                not isinstance(step_copy["practice"], list)
                or not all(isinstance(a, str) and a for a in step_copy["practice"])
            )
        ):
            raise A1TrialStructureError(
                CODE_WRITER_STRUCTURE_INVALID, f"step {sid} practice must be a list of activity ids"
            )
        if step_copy.get("task") is not None:
            preserved_tasks.append(step_copy["task"])
        new_steps.append(step_copy)

    # Lock introduced letters, grammar, and vocabulary to the plan's exact union (prevents widening taught letters).
    for field in ("letters", "grammar", "vocabulary"):
        if writer_intro[field] != plan_intro[field]:
            raise A1TrialStructureError(
                CODE_PLAN_LOCKED_FIELD,
                f"writer_structure steps introduces.{field} ({sorted(writer_intro[field])}) must equal "
                f"the approved plan's introduces.{field} ({sorted(plan_intro[field])})",
            )

    # Step freedom cannot drop approved pictures or move a cue into or out of the assessment.
    def picture_uses(steps):
        return sorted(
            (bool(step.get("task")), ref)
            for step in steps for ref in step.get("evidence") or [] if ref.startswith("I-")
        )

    if picture_uses(new_steps) != picture_uses(effective.get("steps") or []):
        raise A1TrialStructureError(CODE_BROKEN_SOURCE_LINK, "writer_structure must preserve planned picture cues")

    # Lock the plan's closing task(s): the writer may not drop or alter the approved final task.
    if plan_tasks and preserved_tasks != plan_tasks:
        raise A1TrialStructureError(
            CODE_FINAL_TASK_MODIFIED,
            "writer_structure must preserve the approved plan's closing task unchanged",
        )
    if not plan_tasks and preserved_tasks:
        raise A1TrialStructureError(
            CODE_FINAL_TASK_MODIFIED,
            "writer_structure may not invent a closing task outside the approved plan",
        )

    # Validate and apply activities.
    plan_acts_by_id = {
        a["id"]: a for a in effective.get("activities") or [] if isinstance(a, Mapping) and isinstance(a.get("id"), str)
    }
    raw_activities = writer_structure.get("activities")
    if raw_activities is None:
        raw_activities = effective.get("activities") or []
    if not isinstance(raw_activities, list):
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "writer_structure.activities must be a list")
    if is_about and raw_activities:
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "about lessons cannot define activities")

    if allowed_activity_types is None and raw_activities:
        from scripts.build.fresh.draft_schema import activity_definitions

        allowed_activity_types = frozenset(activity_definitions(level))

    seen_act_ids: set[str] = set()
    new_activities: list[dict[str, Any]] = []
    for idx, act in enumerate(raw_activities):
        if not isinstance(act, Mapping):
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"activities[{idx}] must be a mapping")
        aid = act.get("id")
        if not isinstance(aid, str) or not aid.strip():
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"activities[{idx}].id must be non-empty")
        if aid in seen_act_ids:
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"duplicate activity id {aid!r}")
        seen_act_ids.add(aid)
        act_type = act.get("type")
        if not isinstance(act_type, str) or (allowed_activity_types is not None and act_type not in allowed_activity_types):
            raise A1TrialStructureError(
                CODE_WRITER_STRUCTURE_INVALID, f"activity {aid!r} has unknown type {act_type!r}"
            )
        placement = act.get("placement")
        if not isinstance(placement, str) or placement not in {"inline", "workbook"}:
            raise A1TrialStructureError(
                CODE_WRITER_STRUCTURE_INVALID, f"activity {aid!r} placement must be 'inline' or 'workbook'"
            )
        act_copy = copy.deepcopy(dict(act))
        # Lock approved learner_reads on any kept plan activity: refuse conflicting/cleared values and copy from plan.
        if aid in plan_acts_by_id and plan_acts_by_id[aid].get("learner_reads"):
            plan_reads = plan_acts_by_id[aid]["learner_reads"]
            if "learner_reads" in act_copy and act_copy["learner_reads"] != plan_reads:
                raise A1TrialStructureError(
                    CODE_PLAN_LOCKED_FIELD,
                    f"writer_structure may not alter or clear learner_reads on activity {aid!r}",
                )
            act_copy["learner_reads"] = copy.deepcopy(plan_reads)
        error_refs = _validate_string_list(act_copy.get("error_refs"), field=f"activity {aid!r} error_refs")
        for ref in error_refs:
            if ref not in pack_ids:
                raise A1TrialStructureError(
                    CODE_BROKEN_SOURCE_LINK, f"activity {aid!r} cites unknown error_ref {ref!r}"
                )
        new_activities.append(act_copy)

    # Refuse dropping any plan activity that declares learner_reads (unaided-reading stop).
    for aid, pact in plan_acts_by_id.items():
        if pact.get("learner_reads") and aid not in seen_act_ids:
            raise A1TrialStructureError(
                CODE_PLAN_LOCKED_FIELD,
                f"writer_structure may not drop learner_reads activity {aid!r}",
            )

    consolidation = writer_structure.get("consolidation")
    if consolidation is None:
        consolidation = list(effective.get("consolidation") or [])
    if not isinstance(consolidation, list) or not all(isinstance(a, str) for a in consolidation):
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "consolidation must be a list of activity ids")
    if is_about and consolidation:
        raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, "about lessons cannot define consolidation")

    # Verify all referenced activity ids exist and have single placement.
    consolidation_set = set(consolidation)
    for aid in consolidation:
        if aid not in seen_act_ids:
            raise A1TrialStructureError(CODE_WRITER_STRUCTURE_INVALID, f"consolidation references unknown activity {aid!r}")
    for step in new_steps:
        for aid in step.get("practice") or []:
            if aid not in seen_act_ids:
                raise A1TrialStructureError(
                    CODE_WRITER_STRUCTURE_INVALID, f"step {step['id']} references unknown activity {aid!r}"
                )
            if aid in consolidation_set:
                raise A1TrialStructureError(
                    CODE_WRITER_STRUCTURE_INVALID,
                    f"activity {aid!r} cannot appear in both step {step['id']} practice and consolidation",
                )

    effective["steps"] = new_steps
    effective["activities"] = new_activities
    effective["consolidation"] = list(consolidation)

    if "dialogue_step" in writer_structure:
        dstep = writer_structure["dialogue_step"]
        if dstep is not None:
            if not isinstance(dstep, str) or dstep not in seen_step_ids:
                raise A1TrialStructureError(
                    CODE_WRITER_STRUCTURE_INVALID, f"dialogue_step {dstep!r} is not in writer_structure.steps"
                )
            if isinstance(effective.get("dialogue"), dict):
                effective["dialogue"]["step"] = dstep
            else:
                effective["dialogue"] = {"step": dstep}
        elif isinstance(effective.get("dialogue"), dict):
            effective.pop("dialogue", None)
    elif isinstance(effective.get("dialogue"), dict):
        plan_dstep = effective["dialogue"].get("step")
        if plan_dstep is not None and plan_dstep not in seen_step_ids:
            raise A1TrialStructureError(
                CODE_WRITER_STRUCTURE_INVALID,
                f"plan dialogue step {plan_dstep!r} was removed without setting dialogue_step",
            )

    return effective


def check_scored_activity_share(lesson: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Stop 3: refuse any non-about trial lesson with half or more of its activities unscored."""
    if lesson.get("kind") == "about":
        return True, None
    activities = [a for a in (lesson.get("activities") or []) if isinstance(a, Mapping)]
    total = len(activities)
    if total == 0:
        return False, f"{CODE_TOO_MANY_UNSCORED}: trial lesson has 0 activities (need strictly more than half scored)"
    unscored = [str(a.get("id")) for a in activities if a.get("type") in UNSCORED_ACTIVITY_TYPES]
    if len(unscored) * 2 >= total:
        return (
            False,
            f"{CODE_TOO_MANY_UNSCORED}: {len(unscored)} of {total} activities are unscored "
            f"({', '.join(unscored)}); trial lessons require strictly more than half scored",
        )
    return True, None
